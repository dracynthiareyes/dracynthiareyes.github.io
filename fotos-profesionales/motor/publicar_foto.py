#!/usr/bin/env python3
"""Automatización de fotos profesionales desde Google Drive hacia Instagram y Facebook.

Flujo diseñado para la Dra. Cynthia Reyes López (@dracynthiareyes):
  1. `preparar`:
     - Lee la carpeta de Google Drive `01-Por-publicar/` ordenada por fecha de subida
       más reciente primero (`createdTime desc`).
     - Omite cualquier archivo cuyo `drive_file_id` ya exista en `historial.json`.
     - Descarga la foto, la convierte a JPG optimizado para Instagram (corrige orientación
       EXIF, soporta HEIC/PNG/WebP/JPG y ajusta relación de aspecto a [4:5, 1.91:1]).
     - Envía la imagen a Gemini (`gemini-4-hydrogen`, `store=False`) para:
         a) Revisar privacidad médica y políticas de Instagram (sin sangre explícita,
            sin rostros de pacientes ni datos clínicos legibles en pantallas/expedientes).
         b) Redactar un caption cálido, profesional y natural con invitación a agendar
            consulta (WTC CDMX y Consulta Virtual, WhatsApp 55 8006 5948 o mensaje directo).
     - Si una foto requiere revisión, la mueve a `03-Revisar/` (si se configuró), la
       registra en `historial.json` y continúa con la siguiente foto más reciente.
     - Guarda el JPG procesado en `fotos-profesionales/publicadas/` y lo registra con
       estado `lista_para_publicar` para que GitHub Pages lo sirva por HTTPS.

  2. `publicar`:
     - Toma la entrada `lista_para_publicar` más reciente de `historial.json`.
     - Espera a que la imagen esté disponible en GitHub Pages (HTTP 200).
     - Publica en Instagram (`@dracynthiareyes`) y en la Página profesional de Facebook.
     - Mueve la foto original en Google Drive a `02-Publicadas/`.
     - Actualiza `historial.json` con `estado: "publicada"`, `ig_media_id` y `fb_post_id`.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

MOTOR_DIR = Path(__file__).resolve().parent
FOTOS_DIR = MOTOR_DIR.parent
REPO_ROOT = FOTOS_DIR.parent
HISTORIAL_PATH = FOTOS_DIR / "historial.json"
PUBLICADAS_DIR = FOTOS_DIR / "publicadas"

GRAPH_BASE = "https://graph.facebook.com/v21.0"
CDMX_TZ = ZoneInfo("America/Mexico_City")
GEMINI_MODEL = "gemini-4-hydrogen"
GEMINI_FALLBACK_MODELS = ("gemini-2.5-flash", "gemini-2.5-pro")
GEMINI_REINTENTOS_POR_MODELO = 2
GEMINI_ESPERA_REINTENTO_SEG = 15
DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive"]
MIME_TYPES_IMAGEN = (
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
)

SYSTEM_PROMPT_DRA = """Eres el asistente editorial de redes sociales de la Dra. Cynthia Reyes López (@dracynthiareyes), especialista en Ginecología, Obstetricia y Ginecología Oncológica certificada por CONACEM, con consultorio en World Trade Center Ciudad de México (WTC CDMX) y modalidad de Consulta Virtual.

Tu tarea es analizar una fotografía profesional real de la Dra. Cynthia y devolver un JSON estricto con:
1. Una evaluación de seguridad médica y privacidad (`apta_para_publicar` y `motivo_revision`).
2. La categoría de la foto y una descripción breve objetiva.
3. Un texto (caption) listo para publicar en Instagram y Facebook.

REGLAS DE SEGURIDAD Y PRIVACIDAD:
- La Dra. Cynthia selecciona y sube manualmente las fotografías que desea compartir en sus redes profesionales, por lo que **debes confiar en su criterio clínico**.
- Las fotos en quirófano, cirugía (incluso si aparece el equipo operando o parte del campo quirúrgico en un contexto médico profesional), consultorio, congresos, ponencias, reconocimientos o con colegas **SÍ son aptas** (`apta_para_publicar = true`).
- Marca `apta_para_publicar = false` ÚNICAMENTE en casos claros de error o privacidad involuntaria:
  * Pantallas, expedientes, recetas o documentos donde se puedan leer con claridad nombres completos, teléfonos o datos personales de una paciente.
  * Rostro identificable de una paciente durante una exploración física o procedimiento clínico.
  * Archivos accidentales que claramente no son fotografías profesionales (capturas de pantalla técnicas, memes, documentos privados o imágenes completamente borrosas/negras).

REGLAS PARA EL CAPTION (en español de México):
- Tono: empático, cálido, humano, profesional y confiable (cercano sin perder rigor médico).
- Escribe en primera persona (voz de la Dra. Cynthia) o en tercera persona profesional consistente — prefiere **primera persona cercana** ("Hoy en consulta...", "Cada cirugía representa...", "Compartiendo actualización médica...").
- Describe con naturalidad lo que realmente se observa en la fotografía. Si el usuario incluyó una nota o nombre de archivo descriptivo, incorpóralo de forma natural.
- **NUNCA inventes** nombres de congresos, hospitales, ciudades, fechas, premios ni datos que no aparezcan claramente en la imagen o en la nota proporcionada.
- Conecta la escena con el cuidado de la salud femenina, la prevención, el acompañamiento cercano o la actualización constante en ginecología y ginecología oncológica.
- Longitud ideal: 2 a 4 párrafos cortos (fáciles de leer en celular, aprox. 70 a 140 palabras en total), con uso muy moderado y elegante de emojis (2 a 4 en todo el texto).
- Incluye SIEMPRE al final una invitación clara a agendar consulta presencial en WTC Ciudad de México o en modalidad Consulta Virtual por WhatsApp al **55 8006 5948** o por **mensaje directo** (NO menciones "en la bio" ni "datos de contacto en la bio").
- Cierra con 4 a 6 hashtags relevantes empezando por `#DraCynthiaReyes #GinecologiaOncologica #GinecologiaCDMX` (NO uses `#OncoUpdates`, ya que ese hashtag se reserva para la serie de infografías educativas).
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


def escribir_github_output(ruta_output: str | None, valores: dict[str, str]) -> None:
    destino = ruta_output or os.environ.get("GITHUB_OUTPUT", "").strip()
    if not destino:
        return
    with open(destino, "a", encoding="utf-8") as fh:
        for k, v in valores.items():
            fh.write(f"{k}={v}\n")


def cargar_historial() -> dict:
    return json.loads(HISTORIAL_PATH.read_text(encoding="utf-8"))


def guardar_historial(historial: dict) -> None:
    HISTORIAL_PATH.write_text(
        json.dumps(historial, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def slug_seguro(texto: str, max_len: int = 32) -> str:
    base = Path(texto).stem.lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return (base[:max_len].strip("-")) or "foto"


def limpiar_pista_nombre(nombre_archivo: str) -> str:
    """Devuelve el nombre del archivo solo si parece descriptivo (no IMG_1234 ni WhatsApp)."""
    stem = Path(nombre_archivo).stem.strip()
    if not stem:
        return ""
    patrones_genericos = (
        r"^(img|dsc|pxl|photo|foto|image|screenshot|captura)[\s_\-0-9a-f]*(wa\d+)?$",
        r"^whatsapp\b.*$",
        r"^[0-9_\-\s]+$",
        r"^[0-9a-f]{8,}$",
    )
    lower = stem.lower()
    for patron in patrones_genericos:
        if re.match(patron, lower):
            return ""
    return re.sub(r"[_\-]+", " ", stem).strip()


# ---------------------------------------------------------------------------
# Google Drive (Service Account)
# ---------------------------------------------------------------------------


def construir_cliente_drive():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    raw = os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        raise RuntimeError(
            "Falta la variable de entorno GDRIVE_SERVICE_ACCOUNT_JSON "
            "(JSON completo de la cuenta de servicio o ruta a archivo local)."
        )

    if raw.startswith("{"):
        info = json.loads(raw)
    else:
        ruta = Path(raw).expanduser()
        if not ruta.exists():
            raise RuntimeError(f"No se encontró el archivo de cuenta de servicio: {ruta}")
        info = json.loads(ruta.read_text(encoding="utf-8"))

    creds = service_account.Credentials.from_service_account_info(info, scopes=DRIVE_SCOPES)
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def listar_fotos_pendientes_drive(service, folder_id: str) -> list[dict]:
    """Lista imágenes en la carpeta de Drive ordenadas de la más reciente a la más antigua."""
    mime_q = " or ".join(f"mimeType='{m}'" for m in MIME_TYPES_IMAGEN)
    query = f"'{folder_id}' in parents and trashed = false and ({mime_q})"
    resp = (
        service.files()
        .list(
            q=query,
            orderBy="createdTime desc",
            pageSize=50,
            fields="files(id, name, mimeType, createdTime, modifiedTime, description, size)",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True,
        )
        .execute()
    )
    return resp.get("files", [])


def descargar_archivo_drive(service, file_id: str) -> bytes:
    from googleapiclient.http import MediaIoBaseDownload

    request = service.files().get_media(fileId=file_id, supportsAllDrives=True)
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return buffer.getvalue()


def mover_archivo_drive(service, file_id: str, destino_folder_id: str) -> None:
    meta = (
        service.files()
        .get(fileId=file_id, fields="parents", supportsAllDrives=True)
        .execute()
    )
    anteriores = ",".join(meta.get("parents", []))
    service.files().update(
        fileId=file_id,
        addParents=destino_folder_id,
        removeParents=anteriores,
        fields="id, parents",
        supportsAllDrives=True,
    ).execute()


# ---------------------------------------------------------------------------
# Procesamiento de imagen para Instagram & Facebook
# ---------------------------------------------------------------------------


def preparar_jpg_para_redes(raw_bytes: bytes, destino_jpg: Path | None = None) -> bytes:
    """Convierte cualquier imagen (incl. HEIC/PNG/WebP) a JPG listo para Instagram Graph API.

    - Corrige orientación EXIF para evitar fotos verticales giradas.
    - Garantiza relación de aspecto dentro del rango permitido por Instagram [0.80, 1.91].
      En fotos verticales muy altas (ej. 9:16), recorta cargando ligeramente hacia arriba
      para no cortar rostros.
    - Escala el lado mayor a máximo 1440 px para mantener nitidez y peso ligero.
    """
    from PIL import Image, ImageOps

    try:
        import pillow_heif

        pillow_heif.register_heif_opener()
    except ImportError:
        pass

    with Image.open(io.BytesIO(raw_bytes)) as img:
        img = ImageOps.exif_transpose(img)

        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            fondo = Image.new("RGB", img.size, (255, 255, 255))
            rgba = img.convert("RGBA")
            fondo.paste(rgba, mask=rgba.split()[-1])
            img = fondo
        elif img.mode != "RGB":
            img = img.convert("RGB")

        w, h = img.size
        ratio = w / h
        min_ratio = 0.80  # 4:5 vertical (mínimo aceptado por Instagram)
        max_ratio = 1.91  # 1.91:1 horizontal (máximo aceptado por Instagram)

        if ratio < min_ratio:
            nuevo_h = int(round(w / min_ratio))
            exceso = h - nuevo_h
            # Sesgo superior (25%) para preservar rostros en retratos verticales
            top = max(0, int(round(exceso * 0.25)))
            img = img.crop((0, top, w, top + nuevo_h))
        elif ratio > max_ratio:
            nuevo_w = int(round(h * max_ratio))
            left = max(0, (w - nuevo_w) // 2)
            img = img.crop((left, 0, left + nuevo_w, h))

        max_side = 1440
        if max(img.size) > max_side:
            img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

        out = io.BytesIO()
        img.save(out, format="JPEG", quality=90, optimize=True, progressive=True)
        jpg_bytes = out.getvalue()

    if destino_jpg is not None:
        destino_jpg.parent.mkdir(parents=True, exist_ok=True)
        destino_jpg.write_bytes(jpg_bytes)

    return jpg_bytes


# ---------------------------------------------------------------------------
# Análisis visual y generación de caption con Gemini (Interactions API)
# ---------------------------------------------------------------------------


def _es_error_transitorio_o_modelo(exc: Exception) -> bool:
    """Detecta errores transitorios (503/429/500/504) o modelo no disponible para aplicar reintento/fallback."""
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status in (404, 429, 500, 502, 503, 504):
        return True
    msg = str(exc).lower()
    indicadores = (
        "503",
        "429",
        "500",
        "502",
        "504",
        "service_unavailable",
        "high demand",
        "overloaded",
        "resource_exhausted",
        "rate limit",
        "temporarily unavailable",
        "internal",
        "not_found",
        "not found",
    )
    return any(tok in msg for tok in indicadores)


def analizar_foto_con_gemini(
    jpg_bytes: bytes,
    nombre_archivo: str,
    nota_drive: str = "",
    modelo: str = GEMINI_MODEL,
) -> dict:
    from google import genai
    from pydantic import BaseModel, Field

    class AnalisisFoto(BaseModel):
        apta_para_publicar: bool = Field(
            description="True si la foto es segura, profesional y apta para publicar en Instagram y Facebook; False si contiene sangre explícita, datos de pacientes o contenido inapropiado."
        )
        motivo_revision: str = Field(
            description="Si apta_para_publicar es False, explica brevemente por qué debe revisarse. Si es True, deja cadena vacía."
        )
        categoria: Literal[
            "consultorio",
            "cirugia",
            "congreso",
            "equipo_medico",
            "trayectoria",
            "general",
        ] = Field(description="Categoría principal de la fotografía.")
        descripcion_breve: str = Field(
            description="Descripción objetiva en 1 frase corta de lo que muestra la fotografía."
        )
        caption: str = Field(
            description="Caption completo listo para publicar en Instagram y Facebook (con CTA a consulta en WTC CDMX / virtual, datos en bio y hashtags). Vacío si apta_para_publicar es False."
        )

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Falta la variable de entorno GEMINI_API_KEY.")

    pista_nombre = limpiar_pista_nombre(nombre_archivo)
    contexto_extra = []
    if nota_drive.strip():
        contexto_extra.append(f"Nota escrita por la Dra. en Drive: {nota_drive.strip()}")
    if pista_nombre:
        contexto_extra.append(f"Nombre descriptivo del archivo: {pista_nombre}")

    prompt_usuario = "Analiza esta fotografía profesional de la Dra. Cynthia Reyes López y genera el resultado estructurado."
    if contexto_extra:
        prompt_usuario += "\n\nContexto adicional proporcionado:\n- " + "\n- ".join(contexto_extra)

    img_b64 = base64.b64encode(jpg_bytes).decode("utf-8")
    modelos_a_probar = [modelo] + [m for m in GEMINI_FALLBACK_MODELS if m != modelo]

    client = genai.Client(api_key=api_key)
    ultimo_error: Exception | None = None

    for idx_m, modelo_actual in enumerate(modelos_a_probar):
        for intento in range(1, GEMINI_REINTENTOS_POR_MODELO + 1):
            try:
                interaction = client.interactions.create(
                    model=modelo_actual,
                    system_instruction=SYSTEM_PROMPT_DRA,
                    input=[
                        {"type": "text", "text": prompt_usuario},
                        {
                            "type": "image",
                            "data": img_b64,
                            "mime_type": "image/jpeg",
                        },
                    ],
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": AnalisisFoto.model_json_schema(),
                    },
                    store=False,
                )
                if not interaction.output_text:
                    raise RuntimeError(
                        f"Gemini ({modelo_actual}) no devolvió texto de salida al analizar la fotografía."
                    )
                analisis = AnalisisFoto.model_validate_json(interaction.output_text)
                if idx_m > 0:
                    print(f"[IA] Análisis completado usando modelo de respaldo: {modelo_actual}")
                return analisis.model_dump()
            except Exception as exc:
                ultimo_error = exc
                if not _es_error_transitorio_o_modelo(exc):
                    raise
                es_ultimo_intento = intento >= GEMINI_REINTENTOS_POR_MODELO
                hay_mas_modelos = idx_m < len(modelos_a_probar) - 1
                if not es_ultimo_intento:
                    print(
                        f"[AVISO] Error temporal en '{modelo_actual}' (intento {intento}/{GEMINI_REINTENTOS_POR_MODELO}): "
                        f"{exc}. Reintentando en {GEMINI_ESPERA_REINTENTO_SEG}s..."
                    )
                    time.sleep(GEMINI_ESPERA_REINTENTO_SEG)
                elif hay_mas_modelos:
                    siguiente = modelos_a_probar[idx_m + 1]
                    print(
                        f"[AVISO] '{modelo_actual}' no disponible tras {GEMINI_REINTENTOS_POR_MODELO} intentos. "
                        f"Cambiando automáticamente a modelo de respaldo '{siguiente}'..."
                    )

    raise RuntimeError(
        f"No se pudo analizar la fotografía con ninguno de los modelos ({', '.join(modelos_a_probar)}): {ultimo_error}"
    ) from ultimo_error


# ---------------------------------------------------------------------------
# Meta Graph API (Instagram + Página de Facebook)
# ---------------------------------------------------------------------------


def http_json(url: str, data: dict | None = None) -> dict:
    encoded = urllib.parse.urlencode(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=encoded, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Error HTTP {e.code} en Meta Graph API: {detalle}") from e


def esperar_url_publica(url: str, timeout_segundos: int = 180, intervalo: int = 10) -> None:
    """Espera a que GitHub Pages publique el archivo JPG y responda HTTP 200."""
    inicio = time.monotonic()
    ultimo_error = ""
    while True:
        req = urllib.request.Request(
            url,
            method="HEAD",
            headers={"User-Agent": "DraCynthia-FotosPublisher/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                if 200 <= resp.status < 300:
                    return
                ultimo_error = f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            ultimo_error = f"HTTP {e.code}"
        except urllib.error.URLError as e:
            ultimo_error = str(e.reason)

        if time.monotonic() - inicio >= timeout_segundos:
            raise TimeoutError(
                f"La imagen no estuvo disponible en GitHub Pages tras {timeout_segundos}s "
                f"({ultimo_error}): {url}"
            )
        print(f"Esperando disponibilidad en GitHub Pages ({ultimo_error})...")
        time.sleep(intervalo)


def publicar_en_instagram(ig_user_id: str, token: str, image_url: str, caption: str) -> str:
    creacion = http_json(
        f"{GRAPH_BASE}/{ig_user_id}/media",
        data={
            "image_url": image_url,
            "caption": caption,
            "access_token": token,
        },
    )
    creation_id = creacion["id"]

    for _ in range(15):
        estado = http_json(
            f"{GRAPH_BASE}/{creation_id}?"
            + urllib.parse.urlencode({"fields": "status_code", "access_token": token})
        )
        code = estado.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Meta reportó error procesando contenedor {creation_id}: {estado}")
        time.sleep(3)
    else:
        raise TimeoutError(f"Tiempo agotado esperando procesamiento de {creation_id}")

    publicado = http_json(
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        data={
            "creation_id": creation_id,
            "access_token": token,
        },
    )
    return publicado["id"]


def obtener_page_access_token(fb_page_id: str, user_token: str) -> str:
    resp = http_json(
        f"{GRAPH_BASE}/{fb_page_id}?"
        + urllib.parse.urlencode({"fields": "access_token", "access_token": user_token})
    )
    page_token = resp.get("access_token")
    if not page_token:
        raise RuntimeError(
            "Meta no devolvió access_token para la Página. Verifica el permiso pages_manage_posts."
        )
    return page_token


def publicar_en_facebook_page(
    fb_page_id: str,
    page_token: str,
    image_url: str,
    caption: str,
) -> str:
    publicado = http_json(
        f"{GRAPH_BASE}/{fb_page_id}/photos",
        data={
            "url": image_url,
            "caption": caption,
            "published": "true",
            "access_token": page_token,
        },
    )
    return publicado.get("post_id") or publicado["id"]


# ---------------------------------------------------------------------------
# Subcomandos CLI
# ---------------------------------------------------------------------------


def cmd_preparar(args: argparse.Namespace) -> None:
    historial = cargar_historial()
    modelo = historial.get("configuracion", {}).get("modelo_ia", GEMINI_MODEL)

    # Modo de prueba local con un archivo en disco (sin necesitar Google Drive)
    if args.foto_local:
        ruta_local = Path(args.foto_local).expanduser().resolve()
        if not ruta_local.exists():
            print(f"No se encontró la foto local: {ruta_local}", file=sys.stderr)
            sys.exit(1)

        print(f"[PRUEBA LOCAL] Procesando: {ruta_local.name}")
        jpg_bytes = preparar_jpg_para_redes(ruta_local.read_bytes())
        analisis = analizar_foto_con_gemini(
            jpg_bytes,
            nombre_archivo=ruta_local.name,
            nota_drive=args.nota_local or "",
            modelo=modelo,
        )
        print(json.dumps(analisis, indent=2, ensure_ascii=False))
        return

    pending_folder_id = os.environ.get("GDRIVE_PENDING_FOLDER_ID", "").strip()
    review_folder_id = os.environ.get("GDRIVE_REVIEW_FOLDER_ID", "").strip()
    if not pending_folder_id:
        print("Falta la variable de entorno GDRIVE_PENDING_FOLDER_ID.", file=sys.stderr)
        sys.exit(1)

    service = construir_cliente_drive()
    archivos = listar_fotos_pendientes_drive(service, pending_folder_id)

    ids_procesados = {
        item.get("drive_file_id")
        for item in historial.get("publicaciones", [])
        if item.get("drive_file_id")
    }

    candidatos = [f for f in archivos if f["id"] not in ids_procesados]
    if not candidatos:
        print("No hay fotos nuevas pendientes en Google Drive. Nada que publicar hoy.")
        escribir_github_output(args.github_output, {"hay_foto": "false"})
        return

    print(f"Se encontraron {len(candidatos)} foto(s) pendiente(s) en Drive (se evaluará la más reciente primero).")

    ahora_cdmx = datetime.now(CDMX_TZ)
    fecha_str = ahora_cdmx.date().isoformat()
    hubo_cambios_historial = False

    for archivo in candidatos:
        file_id = archivo["id"]
        nombre = archivo["name"]
        nota = archivo.get("description", "") or ""
        print(f"\nEvaluando foto más reciente: {nombre} (id={file_id}, creada={archivo.get('createdTime')})")

        raw_bytes = descargar_archivo_drive(service, file_id)
        jpg_bytes = preparar_jpg_para_redes(raw_bytes)
        analisis = analizar_foto_con_gemini(
            jpg_bytes,
            nombre_archivo=nombre,
            nota_drive=nota,
            modelo=modelo,
        )

        if not analisis["apta_para_publicar"]:
            motivo = analisis.get("motivo_revision") or "Marcada para revisión manual por filtro de seguridad."
            print(f"[REVISIÓN] Foto omitida: {motivo}")

            if not args.dry_run:
                if review_folder_id:
                    mover_archivo_drive(service, file_id, review_folder_id)
                    print(f"Archivo movido a carpeta de revisión ({review_folder_id}).")

                historial["publicaciones"].append(
                    {
                        "drive_file_id": file_id,
                        "nombre_original": nombre,
                        "drive_created_time": archivo.get("createdTime"),
                        "estado": "requiere_revision",
                        "motivo_revision": motivo,
                        "categoria": analisis.get("categoria", "general"),
                        "descripcion_breve": analisis.get("descripcion_breve", ""),
                        "evaluada_en": ahora_cdmx.isoformat(),
                    }
                )
                hubo_cambios_historial = True
            continue

        # Foto apta para publicar
        slug = slug_seguro(nombre)
        id_corto = file_id[:8]
        nombre_jpg = f"{fecha_str}-{id_corto}-{slug}.jpg"
        ruta_jpg = PUBLICADAS_DIR / nombre_jpg
        imagen_relativa = f"fotos-profesionales/publicadas/{nombre_jpg}"

        print(f"[APTA] Categoría: {analisis['categoria']} — {analisis['descripcion_breve']}")
        print("-" * 50)
        print(analisis["caption"])
        print("-" * 50)

        if args.dry_run:
            print("[DRY-RUN] No se guardaron archivos, no se movió nada en Drive y no se publicó.")
            escribir_github_output(args.github_output, {"hay_foto": "false"})
            return

        PUBLICADAS_DIR.mkdir(parents=True, exist_ok=True)
        ruta_jpg.write_bytes(jpg_bytes)

        historial["publicaciones"].append(
            {
                "drive_file_id": file_id,
                "nombre_original": nombre,
                "drive_created_time": archivo.get("createdTime"),
                "nota_drive": nota,
                "categoria": analisis["categoria"],
                "descripcion_breve": analisis["descripcion_breve"],
                "caption": analisis["caption"].strip(),
                "imagen_relativa": imagen_relativa,
                "estado": "lista_para_publicar",
                "preparada_en": ahora_cdmx.isoformat(),
            }
        )
        guardar_historial(historial)
        print(f"Foto guardada en {imagen_relativa} y marcada como lista_para_publicar.")
        escribir_github_output(
            args.github_output,
            {
                "hay_foto": "true",
                "drive_file_id": file_id,
                "imagen_relativa": imagen_relativa,
            },
        )
        return

    # Si todas las fotos candidatas fueron marcadas para revisión
    if hubo_cambios_historial and not args.dry_run:
        guardar_historial(historial)
    print("No quedó ninguna foto apta para publicar en este intento.")
    escribir_github_output(args.github_output, {"hay_foto": "false"})


def cmd_publicar(args: argparse.Namespace) -> None:
    historial = cargar_historial()
    publicaciones = historial.get("publicaciones", [])

    entrada = None
    for item in reversed(publicaciones):
        if args.file_id:
            if item.get("drive_file_id") == args.file_id:
                entrada = item
                break
        elif item.get("estado") == "lista_para_publicar":
            entrada = item
            break

    if not entrada:
        print("No hay ninguna foto en estado 'lista_para_publicar'. Nada que publicar.")
        return

    base_url = historial["configuracion"]["base_url_pages"].rstrip("/")
    image_url = f"{base_url}/{entrada['imagen_relativa']}"
    caption = entrada["caption"].strip()

    print(f"Publicando foto: {entrada['nombre_original']} ({entrada['categoria']})")
    print(f"URL pública: {image_url}")

    if args.dry_run:
        print("[DRY-RUN] Caption a publicar:")
        print("-" * 50)
        print(caption)
        print("-" * 50)
        return

    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    ig_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    fb_page_id = os.environ.get("FB_PAGE_ID", "").strip()
    fb_page_token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    published_folder_id = os.environ.get("GDRIVE_PUBLISHED_FOLDER_ID", "").strip()

    if not args.solo_facebook and (not ig_user_id or not ig_token):
        print("Faltan variables de entorno IG_USER_ID o IG_ACCESS_TOKEN.", file=sys.stderr)
        sys.exit(1)

    if args.solo_facebook and (not fb_page_id or (not fb_page_token and not ig_token)):
        print("Faltan variables de entorno FB_PAGE_ID o token de Facebook.", file=sys.stderr)
        sys.exit(1)

    esperar_url_publica(image_url, timeout_segundos=args.timeout_pages)

    publicado_en_algun_canal = False

    if not args.solo_facebook:
        media_id = publicar_en_instagram(ig_user_id, ig_token, image_url, caption)
        entrada["ig_media_id"] = media_id
        publicado_en_algun_canal = True
        print(f"[OK] Publicado en Instagram. media_id={media_id}")

    if not args.solo_instagram and fb_page_id:
        try:
            token_fb = fb_page_token or obtener_page_access_token(fb_page_id, ig_token)
            fb_post_id = publicar_en_facebook_page(fb_page_id, token_fb, image_url, caption)
            entrada["fb_post_id"] = fb_post_id
            publicado_en_algun_canal = True
            print(f"[OK] Publicado en Página de Facebook. post_id={fb_post_id}")
        except Exception as exc:
            if args.solo_facebook:
                raise
            print(
                f"[AVISO] Instagram se publicó bien, pero falló Facebook Page: {exc}",
                file=sys.stderr,
            )

    if publicado_en_algun_canal:
        entrada["estado"] = "publicada"
        entrada["publicada_en"] = datetime.now(CDMX_TZ).isoformat()

        if published_folder_id and entrada.get("drive_file_id"):
            try:
                service = construir_cliente_drive()
                mover_archivo_drive(service, entrada["drive_file_id"], published_folder_id)
                entrada["movida_a_publicadas_drive"] = True
                print(f"[OK] Foto movida en Google Drive a 02-Publicadas ({published_folder_id}).")
            except Exception as exc:
                entrada["movida_a_publicadas_drive"] = False
                print(
                    f"[AVISO] Se publicó en redes, pero no se pudo mover en Drive: {exc}",
                    file=sys.stderr,
                )

        guardar_historial(historial)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Publicador automático de fotos profesionales desde Google Drive (IG + FB)."
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_prep = sub.add_parser(
        "preparar",
        help="Descarga la foto más reciente de Drive, la adapta a JPG y genera el caption con Gemini.",
    )
    p_prep.add_argument("--dry-run", action="store_true", help="Analiza y muestra el caption sin guardar ni mover.")
    p_prep.add_argument("--foto-local", help="Ruta local de una foto para probar Gemini Vision sin Google Drive.")
    p_prep.add_argument("--nota-local", help="Nota opcional de contexto para usar junto con --foto-local.")
    p_prep.add_argument("--github-output", help="Archivo GITHUB_OUTPUT opcional.")
    p_prep.set_defaults(func=cmd_preparar)

    p_pub = sub.add_parser(
        "publicar",
        help="Publica en Instagram y Facebook la foto previamente preparada y la mueve a 02-Publicadas en Drive.",
    )
    p_pub.add_argument("--file-id", help="Drive file_id específico a publicar (opcional).")
    p_pub.add_argument("--solo-facebook", action="store_true", help="Publicar solo en Página de Facebook.")
    p_pub.add_argument("--solo-instagram", action="store_true", help="Publicar solo en Instagram.")
    p_pub.add_argument("--dry-run", action="store_true", help="Muestra qué se publicaría sin llamar a Meta.")
    p_pub.add_argument(
        "--timeout-pages",
        type=int,
        default=180,
        help="Segundos máximos de espera para que GitHub Pages sirva la imagen (default: 180).",
    )
    p_pub.set_defaults(func=cmd_publicar)

    args = parser.parse_args()
    cargar_env_local()
    args.func(args)


if __name__ == "__main__":
    main()
