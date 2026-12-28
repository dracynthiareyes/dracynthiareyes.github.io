#!/usr/bin/env python3
"""Motor reutilizable para generar entregas de OncoUpdates (HTML, PNG 1080x1350 y caption.md)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

MOTOR_DIR = Path(__file__).resolve().parent
ONCO_DIR = MOTOR_DIR.parent
REPO_ROOT = ONCO_DIR.parent
HISTORIAL_PATH = ONCO_DIR / "historial.json"
BANCO_PATH = ONCO_DIR / "banco_temas.json"
ENTREGAS_DIR = ONCO_DIR / "entregas"
CDMX_TZ = ZoneInfo("America/Mexico_City")
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
]

sys.path.insert(0, str(MOTOR_DIR))
from paletas import CATEGORIAS, ORDEN_LAYOUTS, ORDEN_PALETAS, PALETAS  # noqa: E402
from plantillas import generar_caption, generar_html  # noqa: E402


def cargar_historial() -> dict:
    with HISTORIAL_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def guardar_historial(historial: dict) -> None:
    with HISTORIAL_PATH.open("w", encoding="utf-8") as f:
        json.dump(historial, f, indent=2, ensure_ascii=False)
        f.write("\n")


def siguiente_opcion(actual: str | None, orden: list[str]) -> str:
    if actual not in orden:
        return orden[0]
    return orden[(orden.index(actual) + 1) % len(orden)]


def proximas_fechas_lmv(desde: date | None = None, cantidad: int = 3) -> list[str]:
    """Devuelve las próximas N fechas de lunes (0), miércoles (2) o viernes (4)."""
    cursor = (desde or date.today()) + timedelta(days=1)
    dias_objetivo = {0, 2, 4}
    resultado = []
    while len(resultado) < cantidad:
        if cursor.weekday() in dias_objetivo:
            resultado.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return resultado


def resolver_chrome() -> str:
    env_chrome = os.environ.get("CHROME_BIN", "").strip()
    if env_chrome and (Path(env_chrome).exists() or shutil.which(env_chrome)):
        return env_chrome
    for cand in CHROME_CANDIDATES:
        if Path(cand).exists():
            return cand
        found = shutil.which(cand)
        if found:
            return found
    raise FileNotFoundError(
        "No se encontró Google Chrome ni Chromium. Define CHROME_BIN o instala google-chrome."
    )


def renderizar_png(html_path: Path, png_path: Path) -> None:
    chrome_bin = resolver_chrome()
    cmd = [
        chrome_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--user-data-dir=/tmp/chrome-infografia",
        "--hide-scrollbars",
        "--window-size=1080,1350",
        "--force-device-scale-factor=1",
        f"--screenshot={png_path}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"Error al renderizar PNG: {res.stderr or res.stdout}")


def convertir_a_jpg(png_path: Path, jpg_path: Path) -> None:
    """Convierte el PNG renderizado a JPEG (formato requerido por Instagram Graph API)."""
    if Path("/usr/bin/sips").exists():
        cmd = [
            "/usr/bin/sips",
            "-s", "format", "jpeg",
            "-s", "formatOptions", "95",
            str(png_path),
            "--out", str(jpg_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not jpg_path.exists():
            raise RuntimeError(f"Error al convertir PNG a JPG con sips: {res.stderr or res.stdout}")
        return
    try:
        from PIL import Image  # type: ignore

        with Image.open(png_path) as img:
            img.convert("RGB").save(jpg_path, "JPEG", quality=95, optimize=True)
    except ImportError as exc:
        raise RuntimeError(
            "No se encontró sips ni Pillow para convertir PNG a JPEG (requerido por Instagram Graph API)."
        ) from exc


def procesar_entrega(spec: dict, historial: dict, sin_render: bool = False) -> dict:
    entregas = historial["entregas"]
    ultima = entregas[-1] if entregas else None

    numero = spec.get("numero") or ((ultima["numero"] + 1) if ultima else 1)
    ultima_paleta = ultima["paleta"] if ultima else None
    ultimo_layout = ultima["layout"] if ultima else None

    paleta = spec.get("paleta") or siguiente_opcion(ultima_paleta, ORDEN_PALETAS)
    if paleta == ultima_paleta:
        raise ValueError(f"La paleta '{paleta}' repite la de la entrega anterior.")
    if paleta not in PALETAS:
        raise ValueError(f"Paleta desconocida: '{paleta}'")

    layout = spec.get("layout") or siguiente_opcion(ultimo_layout, ORDEN_LAYOUTS)
    if layout not in ORDEN_LAYOUTS:
        raise ValueError(f"Layout desconocido: '{layout}'")

    categoria_id = int(spec["categoria_id"])
    categoria_nombre = spec.get("categoria_nombre") or CATEGORIAS[categoria_id]

    slug = spec["slug"]
    carpeta = ENTREGAS_DIR / f"{numero:02d}-{slug}"
    carpeta.mkdir(parents=True, exist_ok=True)

    datos_render = {
        **spec,
        "numero": numero,
        "paleta": paleta,
        "layout": layout,
        "categoria_nombre": categoria_nombre,
    }

    html_path = carpeta / "infografia.html"
    png_path = carpeta / f"oncoupdates-{numero:02d}-{slug}.png"
    jpg_path = carpeta / f"oncoupdates-{numero:02d}-{slug}.jpg"
    caption_path = carpeta / "caption.md"

    html_path.write_text(generar_html(datos_render), encoding="utf-8")
    caption_path.write_text(generar_caption(datos_render), encoding="utf-8")

    if not sin_render:
        renderizar_png(html_path, png_path)
        convertir_a_jpg(png_path, jpg_path)

    registro = {
        "numero": numero,
        "slug": slug,
        "fecha_programada": spec.get("fecha_programada"),
        "categoria_id": categoria_id,
        "categoria_nombre": categoria_nombre,
        "paleta": paleta,
        "layout": layout,
        "titulo": spec["titulo"],
        "fuente": spec["fuente"],
        "imagen_relativa": str(jpg_path.relative_to(REPO_ROOT)),
        "caption_relativa": str(caption_path.relative_to(REPO_ROOT)),
        "estado": "programada" if spec.get("fecha_programada") else "borrador",
        "ig_media_id": None,
        "publicada_en": None,
    }
    entregas.append(registro)
    return registro


def main() -> None:
    parser = argparse.ArgumentParser(description="Generador OncoUpdates")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_gen = sub.add_parser("generar", help="Genera 1 entrega o un lote desde un JSON")
    p_gen.add_argument("archivo_json", type=Path, help="Ruta al JSON (objeto o lista)")
    p_gen.add_argument("--sin-render", action="store_true", help="Solo HTML y caption.md")

    p_fechas = sub.add_parser("proximas-fechas", help="Muestra próximos lunes/miércoles/viernes")
    p_fechas.add_argument("--cantidad", type=int, default=3)

    p_lote = sub.add_parser(
        "lote-semanal",
        help="Genera las próximas N entregas automáticamente desde banco_temas.json",
    )
    p_lote.add_argument("--cantidad", type=int, default=3, help="Entregas a generar (default: 3)")
    p_lote.add_argument("--banco", type=Path, default=BANCO_PATH, help="Ruta a banco_temas.json")
    p_lote.add_argument(
        "--formato",
        choices=["carrusel", "clasico"],
        default="carrusel",
        help="Formato de salida: carrusel de 6 láminas (default) o infografía clásica de 1 imagen",
    )
    p_lote.add_argument("--sin-render", action="store_true", help="Solo HTML y caption.md")
    p_lote.add_argument(
        "--sin-recarga",
        action="store_true",
        help="No llamar a Gemini aunque se agoten los temas de banco_temas.json",
    )
    p_lote.add_argument(
        "--recarga-cantidad",
        type=int,
        default=12,
        help="Cantidad de temas nuevos a generar con Gemini al recargar el banco (default: 12)",
    )
    p_lote.add_argument(
        "--forzar",
        action="store_true",
        help="Generar aunque ya existan entregas pendientes programadas",
    )

    args = parser.parse_args()

    if args.comando == "proximas-fechas":
        for f in proximas_fechas_lmv(cantidad=args.cantidad):
            print(f)
        return

    if args.comando == "lote-semanal":
        historial = cargar_historial()
        hoy_cdmx = datetime.now(CDMX_TZ).date()
        pendientes = [
            e
            for e in historial["entregas"]
            if e.get("estado") == "programada"
            and e.get("fecha_programada")
            and date.fromisoformat(e["fecha_programada"]) >= hoy_cdmx
        ]
        if len(pendientes) >= args.cantidad and not args.forzar:
            print(
                f"Ya hay {len(pendientes)} entrega(s) futura(s) programada(s). "
                "Nada que generar (usa --forzar para agregar más)."
            )
            return

        if not args.banco.exists():
            raise FileNotFoundError(f"No existe el banco de temas: {args.banco}")

        banco = json.loads(args.banco.read_text(encoding="utf-8"))
        slugs_usados = {e["slug"] for e in historial["entregas"]}
        disponibles = [t for t in banco if t["slug"] not in slugs_usados]
        if len(disponibles) < args.cantidad and not args.sin_recarga:
            if os.environ.get("GEMINI_API_KEY", "").strip():
                from recargar_banco import recargar_banco_con_gemini

                print(
                    f"Quedan solo {len(disponibles)} tema(s) disponibles en {args.banco.name}. "
                    f"Recargando automáticamente +{args.recarga_cantidad} temas con Gemini..."
                )
                nuevos = recargar_banco_con_gemini(
                    cantidad=args.recarga_cantidad,
                    banco_path=args.banco,
                    historial_path=HISTORIAL_PATH,
                )
                print(f"[OK] Banco recargado automáticamente con {len(nuevos)} tema(s) nuevos.")
                banco = json.loads(args.banco.read_text(encoding="utf-8"))
                disponibles = [t for t in banco if t["slug"] not in slugs_usados]
            else:
                print(
                    f"[AVISO] Solo quedan {len(disponibles)} tema(s) y no está configurada GEMINI_API_KEY "
                    "para recarga automática."
                )

        if not disponibles:
            print("No quedan temas sin usar en banco_temas.json. Agrega nuevos temas al banco.")
            return

        fechas_existentes = [
            date.fromisoformat(e["fecha_programada"])
            for e in historial["entregas"]
            if e.get("fecha_programada")
        ]
        base_fecha = max([hoy_cdmx] + fechas_existentes)
        a_generar = min(args.cantidad, len(disponibles))
        fechas = proximas_fechas_lmv(desde=base_fecha, cantidad=a_generar)

        generados = []
        for tema, fecha_prog in zip(disponibles[:a_generar], fechas):
            spec = {**tema, "fecha_programada": fecha_prog}
            reg = None
            if args.formato == "carrusel" and not args.sin_render:
                entregas = historial["entregas"]
                ultima = entregas[-1] if entregas else None
                numero = (ultima["numero"] + 1) if ultima else 1
                ultima_paleta = ultima["paleta"] if ultima else None
                paleta = spec.get("paleta") or siguiente_opcion(ultima_paleta, ORDEN_PALETAS)
                if paleta == ultima_paleta:
                    paleta = siguiente_opcion(paleta, ORDEN_PALETAS)
                categoria_id = int(spec["categoria_id"])
                categoria_nombre = spec.get("categoria_nombre") or CATEGORIAS[categoria_id]
                slug = spec["slug"]
                out_dir = ENTREGAS_DIR / f"{numero:02d}-{slug}" / "carrusel"
                try:
                    from generar_carrusel_ai import generar_carrusel_desde_tema

                    jpgs = generar_carrusel_desde_tema(
                        tema=spec,
                        numero=numero,
                        paleta=paleta,
                        categoria_nombre=categoria_nombre,
                        out_dir=out_dir,
                    )
                    rels = [str(p.relative_to(REPO_ROOT)) for p in jpgs]
                    reg = {
                        "numero": numero,
                        "slug": slug,
                        "fecha_programada": fecha_prog,
                        "categoria_id": categoria_id,
                        "categoria_nombre": categoria_nombre,
                        "paleta": paleta,
                        "formato": "carrusel",
                        "layout": "carrusel_6",
                        "titulo": spec["titulo"],
                        "fuente": spec["fuente"],
                        "imagen_relativa": rels[0],
                        "imagenes_relativas": rels,
                        "caption_relativa": str((out_dir / "caption.md").relative_to(REPO_ROOT)),
                        "estado": "programada",
                        "ig_media_id": None,
                        "publicada_en": None,
                    }
                    entregas.append(reg)
                except Exception as exc:
                    print(
                        f"[AVISO] No se pudo generar carrusel ilustrado para {slug} ({exc}). "
                        "Usando formato clásico de respaldo."
                    )

            if reg is None:
                reg = procesar_entrega(spec, historial, sin_render=args.sin_render)

            generados.append(reg)
            print(
                f"[OK] OncoUpdates {reg['numero']:02d} ({reg['slug']}) | "
                f"formato={reg.get('formato', 'clasico')} | paleta={reg['paleta']} | "
                f"layout={reg['layout']} | fecha={reg['fecha_programada']}"
            )

        guardar_historial(historial)
        restantes = len(disponibles) - len(generados)
        print(
            f"Lote semanal generado ({len(generados)} entrega(s)). "
            f"Temas restantes en banco_temas.json: {restantes}."
        )
        return

    payload = json.loads(args.archivo_json.read_text(encoding="utf-8"))
    specs = payload if isinstance(payload, list) else [payload]

    historial = cargar_historial()
    generados = []
    for spec in specs:
        reg = procesar_entrega(spec, historial, sin_render=args.sin_render)
        generados.append(reg)
        print(
            f"[OK] OncoUpdates {reg['numero']:02d} ({reg['slug']}) | "
            f"paleta={reg['paleta']} | layout={reg['layout']} | fecha={reg['fecha_programada']}"
        )

    guardar_historial(historial)
    print(f"Historial actualizado ({len(generados)} entrega(s) agregada(s)).")


if __name__ == "__main__":
    main()
