#!/usr/bin/env python3
"""Publica en Instagram (@dracynthiareyes) la entrega programada de OncoUpdates para hoy."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MOTOR_DIR = Path(__file__).resolve().parent
ONCO_DIR = MOTOR_DIR.parent
REPO_ROOT = ONCO_DIR.parent
HISTORIAL_PATH = ONCO_DIR / "historial.json"
GRAPH_BASE = "https://graph.facebook.com/v21.0"
CDMX_TZ = ZoneInfo("America/Mexico_City")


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


def http_json(url: str, data: dict | None = None) -> dict:
    encoded = urllib.parse.urlencode(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=encoded, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Error HTTP {e.code} en Meta Graph API: {detalle}") from e


def verificar_url_publica(url: str) -> None:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "OncoUpdates-Publisher/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status >= 400:
                raise RuntimeError(f"La imagen devolvió HTTP {resp.status}: {url}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"La imagen aún no está disponible en GitHub Pages ({e.code}): {url}") from e


def seleccionar_entrega(historial: dict, fecha_obj: str, numero: int | None) -> dict | None:
    for item in historial["entregas"]:
        if numero is not None:
            if item["numero"] == numero:
                return item
        elif item.get("estado") == "programada" and item.get("fecha_programada") == fecha_obj:
            return item
    return None


def _esperar_contenedor_ig(creation_id: str, token: str) -> None:
    """Espera a que Meta procese un contenedor de medios de Instagram."""
    for _ in range(15):
        estado = http_json(
            f"{GRAPH_BASE}/{creation_id}?"
            + urllib.parse.urlencode({"fields": "status_code", "access_token": token})
        )
        code = estado.get("status_code")
        if code == "FINISHED":
            return
        if code == "ERROR":
            raise RuntimeError(f"Meta reportó error procesando el contenedor {creation_id}: {estado}")
        time.sleep(3)
    raise TimeoutError(f"Tiempo agotado esperando procesamiento de {creation_id}")


def publicar_en_instagram(ig_user_id: str, token: str, image_url: str, caption: str) -> str:
    # 1. Crear contenedor de medios
    creacion = http_json(
        f"{GRAPH_BASE}/{ig_user_id}/media",
        data={
            "image_url": image_url,
            "caption": caption,
            "access_token": token,
        },
    )
    creation_id = creacion["id"]

    # 2. Esperar a que Meta procese la imagen
    _esperar_contenedor_ig(creation_id, token)

    # 3. Publicar contenedor
    publicado = http_json(
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        data={
            "creation_id": creation_id,
            "access_token": token,
        },
    )
    return publicado["id"]


def publicar_carrusel_en_instagram(
    ig_user_id: str,
    token: str,
    image_urls: list[str],
    caption: str,
) -> str:
    """Publica un carrusel nativo (2-10 imágenes JPEG en orden exacto) en Instagram."""
    children_ids: list[str] = []
    for idx, url in enumerate(image_urls, start=1):
        hijo = http_json(
            f"{GRAPH_BASE}/{ig_user_id}/media",
            data={
                "image_url": url,
                "is_carousel_item": "true",
                "access_token": token,
            },
        )
        child_id = hijo["id"]
        _esperar_contenedor_ig(child_id, token)
        children_ids.append(child_id)
        print(f"  [IG] Lámina {idx}/{len(image_urls)} lista (container={child_id})")

    padre = http_json(
        f"{GRAPH_BASE}/{ig_user_id}/media",
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(children_ids),
            "caption": caption,
            "access_token": token,
        },
    )
    parent_id = padre["id"]
    _esperar_contenedor_ig(parent_id, token)

    publicado = http_json(
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        data={
            "creation_id": parent_id,
            "access_token": token,
        },
    )
    return publicado["id"]


def obtener_page_access_token(fb_page_id: str, user_token: str) -> str:
    """Obtiene el Page Access Token de la Página de Facebook usando el token de usuario."""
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
    """Publica la misma infografía y caption en la Página profesional de Facebook."""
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


def publicar_multifoto_en_facebook_page(
    fb_page_id: str,
    page_token: str,
    image_urls: list[str],
    caption: str,
) -> str:
    """Publica varias fotos ordenadas (attached_media[0..N]) en la Página de Facebook."""
    payload: dict[str, str] = {
        "message": caption,
        "access_token": page_token,
    }
    for idx, url in enumerate(image_urls):
        subida = http_json(
            f"{GRAPH_BASE}/{fb_page_id}/photos",
            data={
                "url": url,
                "published": "false",
                "access_token": page_token,
            },
        )
        media_fbid = subida["id"]
        payload[f"attached_media[{idx}]"] = json.dumps({"media_fbid": media_fbid})
        print(f"  [FB] Lámina {idx + 1}/{len(image_urls)} cargada (media_fbid={media_fbid})")

    publicado = http_json(f"{GRAPH_BASE}/{fb_page_id}/feed", data=payload)
    return publicado["id"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Publicador Instagram Graph API para OncoUpdates")
    parser.add_argument("--fecha", help="Fecha YYYY-MM-DD (por defecto hoy en America/Mexico_City)")
    parser.add_argument("--numero", type=int, help="Forzar publicación de un número específico")
    parser.add_argument("--solo-facebook", action="store_true", help="Publicar únicamente en la Página de Facebook (sin duplicar en Instagram)")
    parser.add_argument("--dry-run", action="store_true", help="Valida todo sin llamar a Meta")
    args = parser.parse_args()

    cargar_env_local()
    fecha_obj = args.fecha or datetime.now(CDMX_TZ).date().isoformat()
    historial = json.loads(HISTORIAL_PATH.read_text(encoding="utf-8"))

    entrega = seleccionar_entrega(historial, fecha_obj, args.numero)
    if not entrega:
        print(f"No hay entregas programadas para {fecha_obj}. Nada que publicar.")
        return

    base_url = historial["configuracion"]["base_url_pages"].rstrip("/")
    imagenes_relativas = entrega.get("imagenes_relativas")
    es_carrusel = isinstance(imagenes_relativas, list) and len(imagenes_relativas) >= 2
    if es_carrusel:
        image_urls = [f"{base_url}/{rel}" for rel in imagenes_relativas]
    else:
        image_urls = [f"{base_url}/{entrega['imagen_relativa']}"]

    caption_path = REPO_ROOT / entrega["caption_relativa"]
    caption = caption_path.read_text(encoding="utf-8").strip()

    print(f"Entrega seleccionada: OncoUpdates {entrega['numero']:02d} — {entrega['titulo']}")
    if es_carrusel:
        print(f"Formato: Carrusel ({len(image_urls)} láminas)")
        for idx, url in enumerate(image_urls, start=1):
            print(f"  Lámina {idx:02d}: {url}")
    else:
        print(f"Formato: Infografía clásica (1 imagen)")
        print(f"Imagen pública: {image_urls[0]}")

    if args.dry_run:
        print("[DRY-RUN] Caption listo:")
        print("-" * 40)
        print(caption)
        print("-" * 40)
        return

    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    fb_page_id = os.environ.get("FB_PAGE_ID", "").strip()

    if args.solo_facebook:
        if not fb_page_id or not token:
            print("Faltan variables de entorno FB_PAGE_ID o IG_ACCESS_TOKEN.", file=sys.stderr)
            sys.exit(1)
        for url in image_urls:
            verificar_url_publica(url)
        fb_page_token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
        if not fb_page_token:
            fb_page_token = obtener_page_access_token(fb_page_id, token)
        if es_carrusel:
            fb_post_id = publicar_multifoto_en_facebook_page(fb_page_id, fb_page_token, image_urls, caption)
        else:
            fb_post_id = publicar_en_facebook_page(fb_page_id, fb_page_token, image_urls[0], caption)
        entrega["fb_post_id"] = fb_post_id
        HISTORIAL_PATH.write_text(
            json.dumps(historial, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[OK] Publicado solo en Página de Facebook. post_id={fb_post_id}")
        return

    if not ig_user_id or not token:
        print("Faltan variables de entorno IG_USER_ID o IG_ACCESS_TOKEN.", file=sys.stderr)
        sys.exit(1)

    for url in image_urls:
        verificar_url_publica(url)
    if es_carrusel:
        media_id = publicar_carrusel_en_instagram(ig_user_id, token, image_urls, caption)
    else:
        media_id = publicar_en_instagram(ig_user_id, token, image_urls[0], caption)

    entrega["estado"] = "publicada"
    entrega["ig_media_id"] = media_id
    entrega["publicada_en"] = datetime.now(CDMX_TZ).isoformat()
    print(f"[OK] Publicado en Instagram. media_id={media_id}")

    if fb_page_id:
        try:
            fb_page_token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
            if not fb_page_token:
                fb_page_token = obtener_page_access_token(fb_page_id, token)
            if es_carrusel:
                fb_post_id = publicar_multifoto_en_facebook_page(fb_page_id, fb_page_token, image_urls, caption)
            else:
                fb_post_id = publicar_en_facebook_page(fb_page_id, fb_page_token, image_urls[0], caption)
            entrega["fb_post_id"] = fb_post_id
            print(f"[OK] Publicado en Página de Facebook. post_id={fb_post_id}")
        except Exception as exc:
            print(f"[AVISO] Instagram se publicó bien, pero falló Facebook Page: {exc}", file=sys.stderr)

    HISTORIAL_PATH.write_text(
        json.dumps(historial, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
