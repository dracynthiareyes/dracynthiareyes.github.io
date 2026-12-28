#!/usr/bin/env python3
"""Generación automática de carruseles narrativos (6 láminas + 3 ilustraciones) con Gemini."""

from __future__ import annotations

import base64
import io
import os
import re
from pathlib import Path

from carrusel import generar_carrusel

TEXT_MODEL = os.environ.get("ONCOUPDATES_GEMINI_MODEL", "gemini-helium")
IMAGE_MODEL = os.environ.get("ONCOUPDATES_IMAGE_MODEL", "gemini-nano-banana-2.1")

ESTILO_PALETA = {
    "rosa_guinda": {
        "bg_hex": "#F4DCE4",
        "ink_hex": "#54122B",
        "accent_hex": "#C83E72",
        "soft_fill": "soft blush pink and warm rose",
    },
    "azul_clinico": {
        "bg_hex": "#E3F4F7",
        "ink_hex": "#0A3944",
        "accent_hex": "#0E7C8B",
        "soft_fill": "soft clinical aqua and pale teal",
    },
    "lila_ciruela": {
        "bg_hex": "#EFE6F7",
        "ink_hex": "#4A2566",
        "accent_hex": "#7C4D9E",
        "soft_fill": "soft lavender and muted plum",
    },
    "blanco_rosa": {
        "bg_hex": "#FFF5F8",
        "ink_hex": "#4D0F2B",
        "accent_hex": "#C83E72",
        "soft_fill": "soft porcelain rose and delicate blush",
    },
    "marfil_dorado": {
        "bg_hex": "#F8F0E3",
        "ink_hex": "#54122B",
        "accent_hex": "#A87B32",
        "soft_fill": "warm ivory cream and soft champagne gold",
    },
}

SYSTEM_PROMPT_CARRUSEL = """Eres el editor médico de la serie **OncoUpdates** (carrusel editorial de 6 láminas para Instagram y Facebook) de la Dra. Cynthia Reyes López (@dracynthiareyes), especialista en Ginecología, Obstetricia y Ginecología Oncológica (CONACEM, WTC CDMX y Consulta Virtual).

Tu tarea es transformar un tema clínico del banco editorial en el guion completo de un carrusel de 6 láminas y 3 prompts de ilustración en inglés para Nano Banana / Gemini Image Generation.

REGLAS DEL GUION (español de México, empático, claro, sin alarmismo, riguroso):
- `s1_title_html`: Pregunta gancho cercana (máx. 62 caracteres). Envuelve 1 a 3 palabras clave en `<em>...</em>`.
- `s1_hand`: Pensamiento o duda real de la paciente entre comillas «...» (máx. 48 caracteres).
- `s2_title_html`: Definición clara y tranquilizadora (máx. 64 caracteres) con 1 a 3 palabras en `<em>...</em>`.
- `s2_sub_html`: Explicación sencilla en 1 frase (máx. 135 caracteres) con 1 frase corta en `<strong>...</strong>`.
- `s2_tag_left` y `s2_tag_right`: 2 etiquetas cortas (2 a 4 palabras cada una) para el diagrama médico.
- `s3_title`: Pregunta o encabezado de proceso/beneficios (máx. 36 caracteres).
- `s3_sub`: Subtítulo corto (máx. 48 caracteres).
- `s3_steps`: Exactamente 3 pasos con `titulo` (máx. 44 caracteres) y `texto` (máx. 115 caracteres).
- `s4_eyebrow`: Etiqueta corta (2 a 4 palabras, ej. "La duda más frecuente").
- `s4_title_html`: Pregunta de pausa tipográfica de alto impacto (máx. 56 caracteres) con 1 a 2 palabras en `<em>...</em>`.
- `s4_sub`: Invitación corta a deslizar terminada en `→` (máx. 52 caracteres).
- `s5_answer`: Respuesta directa y tranquilizadora (2 a 4 palabras, ej. "¡No necesariamente!", "Cada caso es único").
- `s5_lead_html`: Explicación clínica clara (máx. 145 caracteres) con 1 frase clave en `<strong>...</strong>`.
- `s5_card_title`: Encabezado de indicaciones (máx. 46 caracteres).
- `s5_bullets_html`: Exactamente 3 viñetas clínicas claras (máx. 110 caracteres cada una) iniciando con `<strong>...</strong>`.
- `s5_note`: Nota empática de cierre aclarando que síntomas o estudios no equivalen automáticamente a cáncer (máx. 115 caracteres).
- `s6_quote_html`: Frase cálida de la Dra. Cynthia entre comillas «...» (máx. 130 caracteres) con 1 frase corta en `<strong>...</strong>`.
- `caption`: Texto completo en texto plano SIN asteriscos de Markdown (`**` ni `*`), empático, con invitación a deslizar, aclaración sin alarmismo, CTA ("Agenda tu consulta presencial en WTC CDMX o en modalidad Virtual por WhatsApp al 55 8006 5948 o por mensaje directo" — NO menciones "en la bio"), fuentes clínicas exactas, aviso educativo y 8–10 hashtags empezando por `#OncoUpdates #DraCynthiaReyes #GinecologiaOncologica`.

REGLAS DE LOS 3 PROMPTS DE ILUSTRACIÓN (en inglés, SIN texto ni letras dentro de la imagen):
- Todas deben especificar: clean editorial medical illustration, delicate smooth ink outlines in the palette dark color (never harsh black), soft matte pastel fills, subtle antique gold (#C99A3B) accents, completely flat uniform solid background color with ZERO gradients, ZERO shadows on edges, ZERO text, ZERO letters, ZERO watermarks.
- `prompt_slide1`: Friendly warm Mexican woman (30-45 years old) in casual ivory blouse with thoughtful or curious expression holding a simple blank paper report or thinking gently, centered with generous margin around her on the flat tinted background.
- `prompt_slide2`: Friendly, non-intimidating, minimalist editorial medical/anatomical illustration explaining the topic clearly with soft matte shapes and a delicate gold circular highlight, centered with generous margin on the flat tinted background.
- `prompt_slide3`: Minimalist circular editorial emblem framed by a thin antique gold ring with a delicate botanical/medical motif (such as a soft flower, ribbon, shield, or gentle medical symbol), centered on a pure flat warm cream `#FCF9F4` background.
"""


def _limpiar_md(texto: str) -> str:
    return re.sub(r"\*+", "", texto).strip()


def _generar_imagen_gemini(client, prompt: str, destino_jpg: Path, aspect_ratio: str = "1:1") -> None:
    from PIL import Image

    interaction = client.interactions.create(
        model=IMAGE_MODEL,
        input=prompt,
        response_modalities=["image"],
        response_format={"type": "image", "aspect_ratio": aspect_ratio},
        store=False,
    )
    img_out = getattr(interaction, "output_image", None)
    if not img_out or not getattr(img_out, "data", None):
        raise RuntimeError(f"Gemini ({IMAGE_MODEL}) no devolvió imagen para {destino_jpg.name}.")

    raw_bytes = base64.b64decode(img_out.data)
    destino_jpg.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(io.BytesIO(raw_bytes)) as img:
        img.convert("RGB").save(destino_jpg, "JPEG", quality=92, optimize=True)


def generar_carrusel_desde_tema(
    tema: dict,
    numero: int,
    paleta: str,
    categoria_nombre: str,
    out_dir: Path,
) -> list[Path]:
    from google import genai
    from pydantic import BaseModel, Field

    class PasoS3(BaseModel):
        titulo: str
        texto: str

    class GuionCarrusel(BaseModel):
        s1_title_html: str
        s1_hand: str
        s2_title_html: str
        s2_sub_html: str
        s2_tag_left: str
        s2_tag_right: str
        s3_title: str
        s3_sub: str
        s3_steps: list[PasoS3] = Field(min_length=3, max_length=3)
        s4_eyebrow: str
        s4_title_html: str
        s4_sub: str
        s5_answer: str
        s5_lead_html: str
        s5_card_title: str
        s5_bullets_html: list[str] = Field(min_length=3, max_length=3)
        s5_note: str
        s6_quote_html: str
        caption: str
        prompt_slide1: str
        prompt_slide2: str
        prompt_slide3: str

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Falta GEMINI_API_KEY para generar carrusel ilustrado automáticamente.")

    estilo = ESTILO_PALETA.get(paleta, ESTILO_PALETA["rosa_guinda"])
    prompt_guion = (
        f"Entrega: OncoUpdates · {numero:02d}\n"
        f"Categoría: {categoria_nombre}\n"
        f"Paleta: {paleta} (fondo plano {estilo['bg_hex']}, tinta oscura {estilo['ink_hex']}, "
        f"acento {estilo['accent_hex']}, rellenos {estilo['soft_fill']})\n"
        f"Título base: {tema['titulo']}\n"
        f"Subtítulo base: {tema['subtitulo']}\n"
        f"Puntos base: {tema.get('items')}\n"
        f"Callout base: {tema.get('callout')}\n"
        f"Fuente clínica exacta: {tema['fuente']}\n"
        f"Contexto caption: {tema.get('caption_intro', '')} {tema.get('caption_cuerpo', '')}\n"
    )

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=TEXT_MODEL,
        system_instruction=SYSTEM_PROMPT_CARRUSEL,
        input=prompt_guion,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": GuionCarrusel.model_json_schema(),
        },
        store=False,
    )
    if not interaction.output_text:
        raise RuntimeError("Gemini no devolvió guion estructurado para el carrusel.")

    guion = GuionCarrusel.model_validate_json(interaction.output_text)

    img_dir = out_dir / "img"
    img_dir.mkdir(parents=True, exist_ok=True)
    _generar_imagen_gemini(client, guion.prompt_slide1, img_dir / "slide1.jpg", aspect_ratio="1:1")
    _generar_imagen_gemini(client, guion.prompt_slide2, img_dir / "slide2.jpg", aspect_ratio="4:3")
    _generar_imagen_gemini(client, guion.prompt_slide3, img_dir / "slide3.jpg", aspect_ratio="1:1")

    spec = {
        "numero": numero,
        "categoria": categoria_nombre,
        "paleta": paleta,
        "out_dir": out_dir,
        "s1_title_html": guion.s1_title_html,
        "s1_hand": guion.s1_hand,
        "s2_title_html": guion.s2_title_html,
        "s2_sub_html": guion.s2_sub_html,
        "s2_tag_left": guion.s2_tag_left,
        "s2_tag_right": guion.s2_tag_right,
        "s3_title": guion.s3_title,
        "s3_sub": guion.s3_sub,
        "s3_steps": [p.model_dump() for p in guion.s3_steps[:3]],
        "s4_eyebrow": guion.s4_eyebrow,
        "s4_title_html": guion.s4_title_html,
        "s4_sub": guion.s4_sub,
        "s5_answer": guion.s5_answer,
        "s5_lead_html": guion.s5_lead_html,
        "s5_card_title": guion.s5_card_title,
        "s5_bullets_html": guion.s5_bullets_html[:3],
        "s5_note": guion.s5_note,
        "s6_quote_html": guion.s6_quote_html,
        "fuentes": tema["fuente"],
        "caption": _limpiar_md(guion.caption),
    }
    return generar_carrusel(spec)
