#!/usr/bin/env python3
"""Recarga automática de onco-updates/banco_temas.json usando Gemini (google-genai)."""

from __future__ import annotations

import argparse
import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Literal

MOTOR_DIR = Path(__file__).resolve().parent
ONCO_DIR = MOTOR_DIR.parent
REPO_ROOT = ONCO_DIR.parent
HISTORIAL_PATH = ONCO_DIR / "historial.json"
BANCO_PATH = ONCO_DIR / "banco_temas.json"

GEMINI_MODEL = os.environ.get("ONCOUPDATES_GEMINI_MODEL", "gemini-4-hydrogen")
ICONOS_VALIDOS = {
    "alerta",
    "reloj",
    "corazon",
    "escudo",
    "lupa",
    "calendario",
    "estetoscopio",
    "check",
}

SYSTEM_PROMPT_ONCOUPDATES = """Eres el editor médico de la serie educativa **OncoUpdates** para Instagram y Facebook de la Dra. Cynthia Reyes López (@dracynthiareyes), especialista en Ginecología, Obstetricia y Ginecología Oncológica certificada por CONACEM (WTC Ciudad de México y Consulta Virtual).

Tu tarea es proponer un nuevo bloque de temas educativos en español de México, rigurosos, empáticos, claros y accesibles para pacientes (sin alarmismo), estrictamente alineados con las guías clínicas internacionales de referencia de la Dra.:
- Guías NCCN (Cáncer de Mama v3.2025, Cáncer de Ovario 2025–2027, Neoplasias Uterinas 2025–2027, Cáncer de Vulva 2026, Cáncer de Vagina 2027)
- ESMO Essentials in Gynaecological Tumours (2024)
- Clasificación OMS de Tumores de Mama
- Atlas de Oncología Ginecológica (UNAM)

REGLAS ESTRICTAS:
1. NUNCA repitas temas ni slugs ya publicados o ya presentes en el banco existente.
2. Rota equilibradamente entre las 7 categorías oficiales (`categoria_id` del 1 al 7):
   1 = Patología Mamaria
   2 = Prevención Cervical
   3 = Salud Ovárica
   4 = Salud Endometrial
   5 = Salud Vulvar y Vaginal
   6 = Prevención y Genética
   7 = Atención Especializada
3. Rota los 4 layouts (`grid_2x2`, `steps_3`, `myth_reality`, `checklist`) respetando EXACTAMENTE el número y tipo de items:
   - `grid_2x2`: exactamente 4 items, cada uno con `icono` (uno de: alerta, reloj, corazon, escudo, lupa, calendario, estetoscopio, check), `titulo` (máx. 38 caracteres) y `texto` (máx. 115 caracteres).
   - `steps_3`: exactamente 3 items, cada uno con `titulo` (máx. 44 caracteres) y `texto` (máx. 145 caracteres).
   - `myth_reality`: exactamente 3 items, cada uno con `mito` (máx. 95 caracteres) y `realidad` (máx. 115 caracteres).
   - `checklist`: exactamente 4 items, cada uno con `titulo` (máx. 44 caracteres) y `texto` (máx. 125 caracteres).
4. Longitudes estrictas para evitar desbordes en la infografía 1080×1350:
   - `titulo`: 28 a 56 caracteres.
   - `titulo_destacado`: frase exacta de 1 a 3 palabras que aparezca textualmente dentro de `titulo`.
   - `subtitulo`: 80 a 135 caracteres.
   - `callout.badge_grande`: 1 a 8 caracteres (ej. "1x Año", "+2 sem", "BI-RADS", "VPH", "Clave").
   - `callout.badge_chico`: 1 a 14 caracteres.
   - `callout.titulo`: 15 a 42 caracteres.
   - `callout.texto`: 75 a 130 caracteres.
5. `caption_intro` y `caption_cuerpo` deben ser texto plano SIN asteriscos de Markdown (`**` ni `*`), empáticos y rigurosos. No incluyas el CTA ni la fuente ni los hashtags dentro de `caption_cuerpo`, porque la plantilla los agrega automáticamente.
6. `fuente` debe citar únicamente guías reales de la lista anterior relevantes al tema (terminada en punto).
7. `hashtags`: 4 a 5 hashtags relevantes en español (sin repetir `#OncoUpdates`, `#DraCynthiaReyes` ni `#GinecologiaOncologica`, que ya se agregan solos).
8. `slug`: kebab-case en minúsculas sin acentos ni ñ (ej. `mama-mastografia-40-anos`).
"""


def cargar_env_local() -> None:
    env_path = REPO_ROOT / ".env"
    if not env_path.exists():
        return
    for linea in env_path.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def sanitizar_slug(texto: str) -> str:
    norm = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    return norm[:52] or "tema-oncoupdates"


def limpiar_markdown(texto: str) -> str:
    return re.sub(r"\*+", "", texto).strip()


def normalizar_tema(raw: dict, slugs_ocupados: set[str]) -> dict | None:
    layout = raw.get("layout")
    if layout not in ("grid_2x2", "steps_3", "myth_reality", "checklist"):
        return None

    slug = sanitizar_slug(raw.get("slug") or raw.get("titulo", ""))
    if slug in slugs_ocupados:
        return None

    items_raw = raw.get("items") or []
    items_limpios = []
    if layout == "myth_reality":
        for it in items_raw[:3]:
            mito = limpiar_markdown(it.get("mito") or "")
            realidad = limpiar_markdown(it.get("realidad") or "")
            if mito and realidad:
                items_limpios.append({"mito": mito, "realidad": realidad})
        if len(items_limpios) < 3:
            return None
    elif layout == "grid_2x2":
        for it in items_raw[:4]:
            icono = (it.get("icono") or "check").strip().lower()
            if icono not in ICONOS_VALIDOS:
                icono = "check"
            t = limpiar_markdown(it.get("titulo") or "")
            tx = limpiar_markdown(it.get("texto") or "")
            if t and tx:
                items_limpios.append({"icono": icono, "titulo": t, "texto": tx})
        if len(items_limpios) < 4:
            return None
    else:
        esperados = 3 if layout == "steps_3" else 4
        for it in items_raw[:esperados]:
            t = limpiar_markdown(it.get("titulo") or "")
            tx = limpiar_markdown(it.get("texto") or "")
            if t and tx:
                items_limpios.append({"titulo": t, "texto": tx})
        if len(items_limpios) < esperados:
            return None

    titulo = limpiar_markdown(raw.get("titulo") or "")
    destacado = limpiar_markdown(raw.get("titulo_destacado") or "")
    if destacado and destacado not in titulo:
        destacado = ""

    callout_raw = raw.get("callout") or {}
    callout = {
        "badge_grande": limpiar_markdown(callout_raw.get("badge_grande") or "Clave")[:10],
        "badge_chico": limpiar_markdown(callout_raw.get("badge_chico") or "Médica")[:16],
        "titulo": limpiar_markdown(callout_raw.get("titulo") or "Valoración oportuna"),
        "texto": limpiar_markdown(callout_raw.get("texto") or ""),
    }

    fuente = limpiar_markdown(raw.get("fuente") or "Guías NCCN (2025–2027) y ESMO Essentials (2024).")
    if not fuente.endswith("."):
        fuente += "."

    hashtags = []
    for h in raw.get("hashtags") or []:
        h_clean = re.sub(r"\s+", "", str(h).strip())
        if not h_clean:
            continue
        if not h_clean.startswith("#"):
            h_clean = f"#{h_clean}"
        hashtags.append(h_clean)

    categoria_id = int(raw.get("categoria_id", 1))
    if categoria_id not in range(1, 8):
        categoria_id = 1

    slugs_ocupados.add(slug)
    return {
        "slug": slug,
        "categoria_id": categoria_id,
        "titulo": titulo,
        "titulo_destacado": destacado,
        "subtitulo": limpiar_markdown(raw.get("subtitulo") or ""),
        "layout": layout,
        "items": items_limpios,
        "callout": callout,
        "fuente": fuente,
        "caption_intro": limpiar_markdown(raw.get("caption_intro") or ""),
        "caption_cuerpo": limpiar_markdown(raw.get("caption_cuerpo") or ""),
        "hashtags": hashtags[:5],
    }


def recargar_banco_con_gemini(
    cantidad: int = 12,
    banco_path: Path = BANCO_PATH,
    historial_path: Path = HISTORIAL_PATH,
    modelo: str = GEMINI_MODEL,
    dry_run: bool = False,
) -> list[dict]:
    from google import genai
    from pydantic import BaseModel, Field

    class ItemTema(BaseModel):
        icono: str = Field(default="", description="Solo para grid_2x2: alerta, reloj, corazon, escudo, lupa, calendario, estetoscopio o check.")
        titulo: str = Field(default="", description="Título del punto (para grid_2x2, steps_3 y checklist).")
        texto: str = Field(default="", description="Descripción del punto (para grid_2x2, steps_3 y checklist).")
        mito: str = Field(default="", description="Solo para myth_reality: afirmación errónea frecuente.")
        realidad: str = Field(default="", description="Solo para myth_reality: aclaración médica precisa.")

    class CalloutTema(BaseModel):
        badge_grande: str = Field(description="Dato corto de 1 a 8 caracteres.")
        badge_chico: str = Field(description="Subetiqueta corta de 1 a 14 caracteres.")
        titulo: str = Field(description="Título breve del bloque destacado.")
        texto: str = Field(description="Mensaje clave empático y claro (75 a 130 caracteres).")

    class TemaBanco(BaseModel):
        slug: str = Field(description="Identificador único en kebab-case sin acentos.")
        categoria_id: Literal[1, 2, 3, 4, 5, 6, 7]
        titulo: str
        titulo_destacado: str
        subtitulo: str
        layout: Literal["grid_2x2", "steps_3", "myth_reality", "checklist"]
        items: list[ItemTema]
        callout: CalloutTema
        fuente: str
        caption_intro: str
        caption_cuerpo: str
        hashtags: list[str]

    class BloqueTemas(BaseModel):
        temas: list[TemaBanco]

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Falta la variable de entorno GEMINI_API_KEY para recargar banco_temas.json.")

    banco_actual = json.loads(banco_path.read_text(encoding="utf-8")) if banco_path.exists() else []
    historial = json.loads(historial_path.read_text(encoding="utf-8")) if historial_path.exists() else {"entregas": []}

    slugs_ocupados = {e["slug"] for e in historial.get("entregas", [])} | {t["slug"] for t in banco_actual}
    titulos_existentes = [e["titulo"] for e in historial.get("entregas", [])] + [
        t["titulo"] for t in banco_actual if t["slug"] not in {e["slug"] for e in historial.get("entregas", [])}
    ]

    resumen_previos = "\n".join(f"- {t}" for t in titulos_existentes)
    prompt_usuario = (
        f"Genera exactamente {cantidad} temas NUEVOS y variados para el banco editorial de OncoUpdates.\n"
        "Asegúrate de cubrir las 7 categorías de forma balanceada y alternar los 4 layouts "
        "(checklist, grid_2x2, steps_3, myth_reality).\n\n"
        f"Temas YA existentes que NO debes repetir ni parafrasear:\n{resumen_previos}\n"
    )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=modelo,
        system_instruction=SYSTEM_PROMPT_ONCOUPDATES,
        input=prompt_usuario,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": BloqueTemas.model_json_schema(),
        },
        store=False,
    )

    if not interaction.output_text:
        raise RuntimeError("Gemini no devolvió contenido al recargar banco_temas.json.")

    bloque = BloqueTemas.model_validate_json(interaction.output_text)
    nuevos_validos = []
    for tema in bloque.temas:
        norm = normalizar_tema(tema.model_dump(), slugs_ocupados)
        if norm:
            nuevos_validos.append(norm)

    if not nuevos_validos:
        raise RuntimeError("Ninguno de los temas devueltos por Gemini pasó la validación editorial.")

    if not dry_run:
        banco_actual.extend(nuevos_validos)
        banco_path.write_text(
            json.dumps(banco_actual, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return nuevos_validos


def main() -> None:
    parser = argparse.ArgumentParser(description="Recarga banco_temas.json usando Gemini")
    parser.add_argument("--cantidad", type=int, default=12, help="Temas nuevos a generar (default: 12)")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar temas generados sin guardar")
    args = parser.parse_args()

    cargar_env_local()
    nuevos = recargar_banco_con_gemini(cantidad=args.cantidad, dry_run=args.dry_run)
    for t in nuevos:
        print(f"[OK] {t['slug']} | cat={t['categoria_id']} | layout={t['layout']} | {t['titulo']}")
    if args.dry_run:
        print(f"[DRY-RUN] {len(nuevos)} tema(s) validados (no guardados).")
    else:
        print(f"Banco actualizado: +{len(nuevos)} tema(s) guardados en {BANCO_PATH.name}.")


if __name__ == "__main__":
    main()
