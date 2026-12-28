#!/usr/bin/env python3
"""Motor de carruseles editoriales (6 láminas 1080x1350 JPEG) para OncoUpdates.

Coexiste con plantillas.py (infografía clásica de 1 imagen) sin modificarlo ni eliminarlo.
"""

from __future__ import annotations

import os
import shutil
import struct
import subprocess
from pathlib import Path

MOTOR_DIR = Path(__file__).resolve().parent
ONCO_DIR = MOTOR_DIR.parent
REPO_ROOT = ONCO_DIR.parent
LOGO_URI = (REPO_ROOT / "assets" / "logo-cr.png").resolve().as_uri()
AVATAR_PATH = MOTOR_DIR / "assets" / "dra_cynthia_avatar.jpg"
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
]

TOTAL_SLIDES = 6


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
        "No se encontró Google Chrome ni Chromium para renderizar el carrusel."
    )


def convertir_png_a_jpg(png_path: Path, jpg_path: Path, quality: int = 92) -> None:
    if Path("/usr/bin/sips").exists():
        env = {**os.environ, "TMPDIR": str(jpg_path.parent)}
        subprocess.run(
            [
                "/usr/bin/sips", "-s", "format", "jpeg",
                "-s", "formatOptions", str(quality),
                str(png_path), "--out", str(jpg_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        return
    from PIL import Image

    with Image.open(png_path) as img:
        img.convert("RGB").save(jpg_path, "JPEG", quality=quality, optimize=True)

TEMAS_PALETA = {
    "rosa_guinda": {
        "dark": "#54122B",
        "primary": "#6B1737",
        "primary_grad": "linear-gradient(135deg, #6B1737 0%, #8C214A 100%)",
        "accent": "#B82E63",
        "accent_soft": "#C83E72",
        "muted": "#6A364B",
        "light_tint": "#F6DCE6",
        "dark_sub": "#F1D4DF",
        "dark_em": "#F6C6D8",
        "pill_bg_soft": "rgba(252, 249, 244, 0.78)",
        "border_soft": "rgba(184, 46, 99, 0.32)",
        "badge_bg": "#FDF4F7",
        "footer_bg": "rgba(107, 23, 55, 0.045)",
        "footer_border": "rgba(107, 23, 55, 0.14)",
    },
    "azul_clinico": {
        "dark": "#0A3944",
        "primary": "#0A3944",
        "primary_grad": "linear-gradient(135deg, #0A3944 0%, #0E6B78 100%)",
        "accent": "#0E7C8B",
        "accent_soft": "#1499AB",
        "muted": "#285863",
        "light_tint": "#DDF2F6",
        "dark_sub": "#D4EEF3",
        "dark_em": "#9CE3EE",
        "pill_bg_soft": "rgba(252, 249, 244, 0.82)",
        "border_soft": "rgba(14, 124, 139, 0.32)",
        "badge_bg": "#EFFAFC",
        "footer_bg": "rgba(10, 57, 68, 0.045)",
        "footer_border": "rgba(10, 57, 68, 0.15)",
    },
    "lila_ciruela": {
        "dark": "#4A2566",
        "primary": "#4A2566",
        "primary_grad": "linear-gradient(135deg, #4A2566 0%, #6D3D91 100%)",
        "accent": "#7C4D9E",
        "accent_soft": "#8B5BB0",
        "muted": "#5E3F78",
        "light_tint": "#EAE0F4",
        "dark_sub": "#E6D9F3",
        "dark_em": "#DFC5F7",
        "pill_bg_soft": "rgba(252, 249, 244, 0.80)",
        "border_soft": "rgba(124, 77, 158, 0.32)",
        "badge_bg": "#F8F4FC",
        "footer_bg": "rgba(74, 37, 102, 0.045)",
        "footer_border": "rgba(74, 37, 102, 0.15)",
    },
    "blanco_rosa": {
        "dark": "#4D0F2B",
        "primary": "#4D0F2B",
        "primary_grad": "linear-gradient(135deg, #4D0F2B 0%, #C83E72 100%)",
        "accent": "#C83E72",
        "accent_soft": "#DC5588",
        "muted": "#6B3D51",
        "light_tint": "#FDE4EE",
        "dark_sub": "#FBE3EC",
        "dark_em": "#F9BDD4",
        "pill_bg_soft": "rgba(255, 255, 255, 0.88)",
        "border_soft": "rgba(200, 62, 114, 0.30)",
        "badge_bg": "#FFF2F7",
        "footer_bg": "rgba(77, 15, 43, 0.04)",
        "footer_border": "rgba(77, 15, 43, 0.14)",
    },
    "marfil_dorado": {
        "dark": "#54122B",
        "primary": "#6B1737",
        "primary_grad": "linear-gradient(135deg, #6B1737 0%, #8C244B 100%)",
        "accent": "#A87B32",
        "accent_soft": "#C99A3B",
        "muted": "#6B4B40",
        "light_tint": "#F4E8D5",
        "dark_sub": "#F7EBD9",
        "dark_em": "#F0CF8E",
        "pill_bg_soft": "rgba(255, 253, 249, 0.86)",
        "border_soft": "rgba(168, 123, 50, 0.34)",
        "badge_bg": "#FCF9F4",
        "footer_bg": "rgba(107, 23, 55, 0.045)",
        "footer_border": "rgba(168, 123, 50, 0.22)",
    },
}


def sample_corner_hex(img_path: Path) -> str:
    """Obtiene el color hex exacto de la esquina superior izquierda de una ilustración."""
    try:
        from PIL import Image

        with Image.open(img_path) as img:
            rgb = img.convert("RGB")
            r, g, b = rgb.getpixel((12, 12))
            return f"#{r:02X}{g:02X}{b:02X}"
    except ImportError:
        pass
    tmp = img_path.parent / f".corner_{img_path.stem}.bmp"
    env = {**os.environ, "TMPDIR": str(img_path.parent)}
    subprocess.run(
        [
            "sips", "-c", "4", "4", "--cropOffset", "12", "12",
            "-s", "format", "bmp", str(img_path), "--out", str(tmp),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
    )
    data = tmp.read_bytes()
    tmp.unlink(missing_ok=True)
    off = struct.unpack_from("<I", data, 10)[0]
    b, g, r = data[off], data[off + 1], data[off + 2]
    return f"#{r:02X}{g:02X}{b:02X}"


def _dots_html(active_idx: int) -> str:
    return "".join(
        f'<span class="dot{" active" if i == active_idx else ""}"></span>'
        for i in range(1, TOTAL_SLIDES + 1)
    )


def _base_css(bg: str, pal: dict, dark: bool = False) -> str:
    text_main = "#FCF9F4" if dark else pal["dark"]
    text_muted = pal["dark_sub"] if dark else pal["muted"]
    border_col = "rgba(230, 196, 120, 0.36)" if dark else "rgba(201, 154, 59, 0.36)"
    pill_bg = "rgba(255, 255, 255, 0.12)" if dark else "rgba(255, 255, 255, 0.80)"
    pill_border = "rgba(230, 196, 120, 0.42)" if dark else pal["footer_border"]
    pill_text = "#FCF9F4" if dark else pal["primary"]
    dot_col = "rgba(252, 249, 244, 0.28)" if dark else "rgba(80, 50, 70, 0.20)"
    dot_active = "#E5C272" if dark else pal["accent"]
    footer_col = pal["dark_sub"] if dark else pal["primary"]

    return f"""
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1080px;
      height: 1350px;
      overflow: hidden;
      background: {bg};
      font-family: "Avenir Next", -apple-system, "Helvetica Neue", Arial, sans-serif;
      color: {text_main};
      -webkit-font-smoothing: antialiased;
    }}
    .canvas {{
      position: relative;
      width: 1080px;
      height: 1350px;
      background: {bg};
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      padding: 58px 76px 52px 76px;
    }}
    .frame {{
      position: absolute;
      inset: 26px;
      border: 1.5px solid {border_col};
      border-radius: 30px;
      pointer-events: none;
      z-index: 10;
    }}
    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      z-index: 2;
    }}
    .series-pill {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 10px 22px;
      border-radius: 999px;
      background: {pill_bg};
      border: 1.2px solid {pill_border};
      font-size: 19px;
      font-weight: 600;
      letter-spacing: 0.02em;
      color: {pill_text};
    }}
    .series-dot {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #C99A3B;
    }}
    .progress {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .slide-num {{
      font-size: 18px;
      font-weight: 600;
      letter-spacing: 0.08em;
      color: {text_muted};
    }}
    .dots {{
      display: flex;
      align-items: center;
      gap: 7px;
    }}
    .dot {{
      width: 8px;
      height: 8px;
      border-radius: 999px;
      background: {dot_col};
    }}
    .dot.active {{
      width: 24px;
      background: {dot_active};
    }}
    .content {{
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      z-index: 2;
    }}
    .footer {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      z-index: 2;
      padding-top: 12px;
    }}
    .brand-mini {{
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    .logo-circle {{
      width: 52px;
      height: 52px;
      border-radius: 50%;
      background: #FFFFFF;
      padding: 3px;
      border: 1.5px solid #C99A3B;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
    }}
    .logo-circle img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      border-radius: 50%;
    }}
    .handle {{
      font-size: 21px;
      font-weight: 600;
      color: {footer_col};
      letter-spacing: 0.01em;
    }}
    .swipe-cue {{
      font-size: 19px;
      font-weight: 600;
      color: {text_muted};
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }}
    .serif {{
      font-family: "Georgia", "Palatino", serif;
    }}
    .art-soft {{
      display: block;
      -webkit-mask-image: radial-gradient(ellipse 72% 72% at 50% 50%, #000 76%, transparent 100%);
      mask-image: radial-gradient(ellipse 72% 72% at 50% 50%, #000 76%, transparent 100%);
    }}
    """


def _wrap_slide(
    idx: int,
    pill_label: str,
    bg: str,
    pal: dict,
    extra_css: str,
    body_html: str,
    dark: bool = False,
    custom_footer: str | None = None,
) -> str:
    footer_html = custom_footer if custom_footer is not None else f"""
    <footer class="footer">
      <div class="brand-mini">
        <div class="logo-circle"><img src="{LOGO_URI}" alt="Logo CR"></div>
        <span class="handle">@dracynthiareyes</span>
      </div>
      <span class="swipe-cue">Desliza →</span>
    </footer>
    """
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <style>
    {_base_css(bg, pal, dark=dark)}
    {extra_css}
  </style>
</head>
<body>
  <div class="canvas">
    <div class="frame"></div>
    <header class="topbar">
      <div class="series-pill"><span class="series-dot"></span>{pill_label}</div>
      <div class="progress">
        <span class="slide-num">0{idx} / 0{TOTAL_SLIDES}</span>
        <div class="dots">{_dots_html(idx)}</div>
      </div>
    </header>
    <main class="content">
      {body_html}
    </main>
    {footer_html}
  </div>
</body>
</html>
"""


def generar_carrusel(spec: dict) -> list[Path]:
    """Construye HTML, renderiza PNG 1080x1350 y convierte a JPEG para un carrusel de 6 láminas."""
    out_dir = Path(spec["out_dir"])
    html_dir = out_dir / "html"
    img_dir = out_dir / "img"
    html_dir.mkdir(parents=True, exist_ok=True)

    pal = TEMAS_PALETA[spec["paleta"]]
    pill_label = f"OncoUpdates · {spec['numero']:02d} · {spec['categoria']}"

    img1 = img_dir / "slide1.jpg"
    img2 = img_dir / "slide2.jpg"
    img3 = img_dir / "slide3.jpg"
    img6 = AVATAR_PATH

    bg1 = sample_corner_hex(img1)
    bg2 = sample_corner_hex(img2)
    bg3 = sample_corner_hex(img3)
    bg6 = sample_corner_hex(img6)

    slides: list[tuple[str, str]] = []

    # ── LÁMINA 1 ──
    s1_css = f"""
    .s1-title {{
      font-size: 58px;
      line-height: 1.14;
      font-weight: 700;
      text-align: center;
      color: {pal['dark']};
      max-width: 890px;
      margin-bottom: 22px;
    }}
    .s1-title em {{ color: {pal['accent']}; font-style: italic; }}
    .s1-hand {{
      font-family: "Bradley Hand", "Noteworthy", "Georgia", cursive;
      font-size: 33px;
      color: {pal['primary']};
      background: {pal['pill_bg_soft']};
      border: 1.5px dashed {pal['border_soft']};
      padding: 12px 30px;
      border-radius: 999px;
      margin-bottom: 14px;
    }}
    .s1-art {{
      width: 625px;
      height: 625px;
      object-fit: contain;
      margin-top: 4px;
    }}
    """
    s1_body = f"""
      <h1 class="serif s1-title">{spec['s1_title_html']}</h1>
      <div class="s1-hand">{spec['s1_hand']}</div>
      <img class="art-soft s1-art" src="{img1.resolve().as_uri()}" alt="Lámina 1" />
    """
    slides.append(("lamina_01", _wrap_slide(1, pill_label, bg1, pal, s1_css, s1_body)))

    # ── LÁMINA 2 ──
    s2_css = f"""
    .s2-title {{
      font-size: 50px;
      line-height: 1.16;
      font-weight: 700;
      text-align: center;
      color: {pal['dark']};
      max-width: 890px;
      margin-bottom: 20px;
    }}
    .s2-title em {{ color: {pal['accent']}; font-style: italic; }}
    .s2-sub {{
      font-size: 26px;
      line-height: 1.42;
      text-align: center;
      color: {pal['muted']};
      max-width: 850px;
      margin-bottom: 22px;
    }}
    .s2-sub strong {{ color: {pal['dark']}; font-weight: 700; }}
    .s2-art-wrap {{
      width: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
    }}
    .s2-art {{
      width: 860px;
      height: 615px;
      object-fit: contain;
    }}
    .s2-captions {{
      width: 780px;
      display: flex;
      justify-content: space-between;
      padding: 0 28px;
      margin-top: -10px;
    }}
    .s2-tag {{
      font-size: 20px;
      font-weight: 600;
      color: {pal['primary']};
      background: rgba(252, 249, 244, 0.88);
      border: 1.2px solid rgba(201, 154, 59, 0.45);
      padding: 8px 20px;
      border-radius: 999px;
    }}
    """
    s2_body = f"""
      <h1 class="serif s2-title">{spec['s2_title_html']}</h1>
      <p class="s2-sub">{spec['s2_sub_html']}</p>
      <div class="s2-art-wrap">
        <img class="art-soft s2-art" src="{img2.resolve().as_uri()}" alt="Lámina 2" />
        <div class="s2-captions">
          <span class="s2-tag">{spec['s2_tag_left']}</span>
          <span class="s2-tag">{spec['s2_tag_right']}</span>
        </div>
      </div>
    """
    slides.append(("lamina_02", _wrap_slide(2, pill_label, bg2, pal, s2_css, s2_body)))

    # ── LÁMINA 3 ──
    s3_css = f"""
    .s3-title {{
      font-size: 54px;
      line-height: 1.12;
      font-weight: 700;
      text-align: center;
      color: {pal['primary']};
      margin-bottom: 12px;
    }}
    .s3-sub {{
      font-size: 22px;
      font-weight: 600;
      color: #8E6424;
      background: rgba(201, 154, 59, 0.13);
      border: 1.2px solid rgba(201, 154, 59, 0.36);
      padding: 8px 24px;
      border-radius: 999px;
      margin-bottom: 6px;
    }}
    .s3-art-box {{
      width: 420px;
      height: 245px;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      margin: 10px 0 18px 0;
    }}
    .s3-art {{
      width: 425px;
      height: 425px;
      object-fit: contain;
    }}
    .steps {{
      width: 100%;
      max-width: 880px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .step-card {{
      display: flex;
      align-items: center;
      gap: 24px;
      background: #FFFFFF;
      border: 1.5px solid rgba(201, 154, 59, 0.34);
      border-radius: 22px;
      padding: 22px 28px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.045);
    }}
    .step-num {{
      flex-shrink: 0;
      width: 58px;
      height: 58px;
      border-radius: 50%;
      background: {pal['primary_grad']};
      color: #FCF9F2;
      font-family: "Georgia", serif;
      font-size: 26px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      border: 2px solid #E5C272;
    }}
    .step-text h2 {{
      font-size: 24px;
      font-weight: 700;
      color: {pal['primary']};
      margin-bottom: 4px;
    }}
    .step-text p {{
      font-size: 22px;
      line-height: 1.36;
      color: {pal['muted']};
    }}
    """
    steps_html = "\n".join(
        f"""        <div class="step-card">
          <div class="step-num">{i}</div>
          <div class="step-text">
            <h2>{st['titulo']}</h2>
            <p>{st['texto']}</p>
          </div>
        </div>"""
        for i, st in enumerate(spec["s3_steps"], start=1)
    )
    s3_body = f"""
      <h1 class="serif s3-title">{spec['s3_title']}</h1>
      <div class="s3-sub">{spec['s3_sub']}</div>
      <div class="s3-art-box"><img class="art-soft s3-art" src="{img3.resolve().as_uri()}" alt="Lámina 3" /></div>
      <div class="steps">
{steps_html}
      </div>
    """
    slides.append(("lamina_03", _wrap_slide(3, pill_label, bg3, pal, s3_css, s3_body)))

    # ── LÁMINA 4 (Pausa tipográfica) ──
    s4_css = f"""
    .s4-eyebrow {{
      font-size: 22px;
      font-weight: 600;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: #E5C272;
      margin-bottom: 34px;
    }}
    .s4-title {{
      font-size: 74px;
      line-height: 1.15;
      font-weight: 700;
      text-align: center;
      color: #FCF9F4;
      max-width: 860px;
      margin-bottom: 44px;
    }}
    .s4-title em {{ color: {pal['dark_em']}; font-style: italic; }}
    .s4-line {{
      width: 110px;
      height: 3px;
      background: linear-gradient(90deg, transparent, #E5C272, transparent);
      margin-bottom: 30px;
    }}
    .s4-sub {{
      font-size: 26px;
      color: {pal['dark_sub']};
      font-weight: 500;
    }}
    """
    s4_body = f"""
      <div class="s4-eyebrow">{spec['s4_eyebrow']}</div>
      <h1 class="serif s4-title">{spec['s4_title_html']}</h1>
      <div class="s4-line"></div>
      <p class="s4-sub">{spec['s4_sub']}</p>
    """
    slides.append(("lamina_04", _wrap_slide(4, pill_label, pal["primary"], pal, s4_css, s4_body, dark=True)))

    # ── LÁMINA 5 (Claridad clínica) ──
    s5_css = f"""
    .s5-wrap {{
      width: 100%;
      max-width: 880px;
      display: flex;
      flex-direction: column;
      gap: 28px;
    }}
    .s5-answer {{
      font-size: 64px;
      line-height: 1.08;
      font-weight: 700;
      color: {pal['accent']};
    }}
    .s5-lead {{
      font-size: 30px;
      line-height: 1.42;
      color: {pal['dark']};
      font-weight: 500;
    }}
    .s5-lead strong {{ color: {pal['primary']}; font-weight: 700; }}
    .s5-card {{
      background: #FFFFFF;
      border: 1.5px solid rgba(201, 154, 59, 0.38);
      border-radius: 26px;
      padding: 36px 40px;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.05);
      display: flex;
      flex-direction: column;
      gap: 22px;
    }}
    .s5-card-title {{
      font-size: 20px;
      font-weight: 700;
      letter-spacing: 0.10em;
      text-transform: uppercase;
      color: #9A7026;
    }}
    .s5-list {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .s5-list li {{
      display: flex;
      align-items: flex-start;
      gap: 16px;
      font-size: 25px;
      line-height: 1.38;
      color: {pal['dark']};
    }}
    .s5-check {{
      flex-shrink: 0;
      width: 34px;
      height: 34px;
      border-radius: 50%;
      background: {pal['light_tint']};
      color: {pal['primary']};
      font-weight: 700;
      font-size: 20px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: 2px;
    }}
    .s5-note {{
      font-size: 23px;
      line-height: 1.42;
      color: {pal['muted']};
      border-left: 4px solid #C99A3B;
      padding-left: 20px;
      font-style: italic;
    }}
    """
    bullets_html = "\n".join(
        f'            <li><span class="s5-check">✓</span><span>{b}</span></li>'
        for b in spec["s5_bullets_html"]
    )
    s5_body = f"""
      <div class="s5-wrap">
        <h1 class="serif s5-answer">{spec['s5_answer']}</h1>
        <p class="s5-lead">{spec['s5_lead_html']}</p>
        <div class="s5-card">
          <div class="s5-card-title">{spec['s5_card_title']}</div>
          <ul class="s5-list">
{bullets_html}
          </ul>
        </div>
        <p class="s5-note">{spec['s5_note']}</p>
      </div>
    """
    slides.append(("lamina_05", _wrap_slide(5, pill_label, bg6, pal, s5_css, s5_body)))

    # ── LÁMINA 6 (Dra. Cynthia + CTA + Fuentes clínicas) ──
    s6_css = f"""
    .s6-bubble {{
      position: relative;
      background: {pal['primary_grad']};
      color: #FCF9F4;
      border-radius: 28px;
      padding: 32px 40px;
      max-width: 860px;
      text-align: center;
      font-size: 28px;
      line-height: 1.42;
      font-weight: 500;
      box-shadow: 0 14px 32px rgba(0, 0, 0, 0.14);
      margin-bottom: 18px;
    }}
    .s6-bubble strong {{ color: {pal['dark_em']}; font-weight: 700; }}
    .s6-bubble::after {{
      content: "";
      position: absolute;
      bottom: -16px;
      left: 50%;
      transform: translateX(-50%);
      border-width: 18px 18px 0 18px;
      border-style: solid;
      border-color: {pal['primary']} transparent transparent transparent;
    }}
    .s6-art {{
      width: 455px;
      height: 455px;
      object-fit: contain;
      margin: 2px 0 10px 0;
    }}
    .s6-cta {{
      width: 100%;
      max-width: 890px;
      background: #FFFFFF;
      border: 2px solid {pal['accent_soft']};
      border-radius: 24px;
      padding: 22px 28px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.06);
    }}
    .s6-cta-left {{
      display: flex;
      align-items: center;
      gap: 18px;
    }}
    .s6-logo {{
      width: 72px;
      height: 72px;
      border-radius: 50%;
      background: #FFFFFF;
      padding: 4px;
      border: 2px solid #C99A3B;
      flex-shrink: 0;
    }}
    .s6-logo img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      border-radius: 50%;
    }}
    .s6-cta-title {{
      font-size: 23px;
      font-weight: 700;
      color: {pal['primary']};
      margin-bottom: 5px;
      white-space: nowrap;
    }}
    .s6-cta-sub {{
      font-size: 18.5px;
      color: {pal['muted']};
      line-height: 1.36;
    }}
    .s6-cta-handle {{
      font-size: 19px;
      font-weight: 700;
      color: {pal['accent']};
      background: {pal['badge_bg']};
      border: 1.2px solid {pal['border_soft']};
      padding: 9px 18px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .s6-footer {{
      background: {pal['footer_bg']};
      border: 1px solid {pal['footer_border']};
      border-radius: 16px;
      padding: 14px 22px;
      text-align: center;
      font-size: 17.5px;
      line-height: 1.42;
      color: {pal['dark']};
      z-index: 2;
      margin-top: 12px;
    }}
    .s6-footer strong {{ color: {pal['primary']}; font-weight: 700; }}
    .s6-disclaimer {{
      display: block;
      margin-top: 4px;
      font-size: 15.5px;
      color: {pal['muted']};
    }}
    """
    s6_body = f"""
      <div class="s6-bubble">{spec['s6_quote_html']}</div>
      <img class="art-soft s6-art" src="{img6.resolve().as_uri()}" alt="Dra. Cynthia Reyes López" />
      <div class="s6-cta">
        <div class="s6-cta-left">
          <div class="s6-logo"><img src="{LOGO_URI}" alt="Logo CR"></div>
          <div>
            <div class="s6-cta-title">Agenda tu consulta · Datos de contacto en la bio</div>
            <div class="s6-cta-sub">Dra. Cynthia Reyes López · Ginecología Oncológica (CONACEM)<br>WTC CDMX y Consulta Virtual</div>
          </div>
        </div>
        <div class="s6-cta-handle">@dracynthiareyes</div>
      </div>
    """
    s6_footer = f"""
    <footer class="s6-footer">
      <strong>Fuentes clínicas:</strong> {spec['fuentes']}
      <span class="s6-disclaimer">Contenido educativo · No sustituye una consulta médica personalizada.</span>
    </footer>
    """
    slides.append(("lamina_06", _wrap_slide(6, pill_label, bg6, pal, s6_css, s6_body, custom_footer=s6_footer)))

    jpg_paths: list[Path] = []
    chrome_bin = resolver_chrome()
    for name, html in slides:
        html_path = html_dir / f"{name}.html"
        png_path = out_dir / f".tmp_{name}.png"
        jpg_path = out_dir / f"{name}.jpg"
        html_path.write_text(html, encoding="utf-8")
        subprocess.run(
            [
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
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        convertir_png_a_jpg(png_path, jpg_path, quality=92)
        png_path.unlink(missing_ok=True)
        jpg_paths.append(jpg_path)

    (out_dir / "caption.md").write_text(spec["caption"].strip() + "\n", encoding="utf-8")
    return jpg_paths


ENTREGAS_PRUEBA = [
    {
        "numero": 9,
        "categoria": "Prevención Cervical",
        "paleta": "rosa_guinda",
        "out_dir": ONCO_DIR / "entregas" / "09-vph-colposcopia-lesiones" / "carrusel",
        "s1_title_html": "¿Te pidieron una <em>colposcopia</em> y te dio nervios?",
        "s1_hand": "«¿Me va a doler? ¿Significa cáncer?»",
        "s2_title_html": "Respira tranquila: es una <em>mirada con lupa</em> al cuello uterino.",
        "s2_sub_html": "El colposcopio <strong>no entra a tu cuerpo</strong>; es un microscopio con luz suave que permite observar detalles invisibles a simple vista.",
        "s2_tag_left": "Colposcopio con luz",
        "s2_tag_right": "Enfoque en cuello uterino",
        "s3_title": "¿Cómo es el estudio?",
        "s3_sub": "Dura entre 10 y 15 minutos en consultorio",
        "s3_steps": [
            {
                "titulo": "Exploración muy similar a un Papanicolaou",
                "texto": "Se coloca un espejo vaginal con suavidad para visualizar el cuello uterino.",
            },
            {
                "titulo": "Soluciones suaves para resaltar detalles",
                "texto": "Se aplican líquidos especiales que ayudan a identificar cualquier zona con cambios celulares.",
            },
            {
                "titulo": "Biopsia dirigida solo si es necesaria",
                "texto": "Si se observa un área distinta, se toma una pequeña muestra para confirmarla con precisión.",
            },
        ],
        "s4_eyebrow": "La duda más frecuente",
        "s4_title_html": "¿Un Papanicolaou alterado significa <em>cáncer</em>?",
        "s4_sub": "Te lo explico con calma en la siguiente lámina →",
        "s5_answer": "¡No necesariamente!",
        "s5_lead_html": "En la mayoría de los casos señala <strong>inflamación o lesiones premalignas por VPH</strong> que pueden vigilarse o tratarse a tiempo, antes de que avancen.",
        "s5_card_title": "¿Cuándo se recomienda una colposcopia?",
        "s5_bullets_html": [
            "<strong>Papanicolaou o prueba de VPH</strong> con resultado alterado.",
            "<strong>Sangrado inusual</strong>, por ejemplo después de tener relaciones sexuales.",
            "<strong>Seguimiento especializado</strong> de lesiones previas del cuello uterino.",
        ],
        "s5_note": "Un resultado alterado no es motivo de pánico: es una oportunidad valiosa para cuidar tu salud con información precisa.",
        "s6_quote_html": "«Un diagnóstico claro a tiempo te da <strong>tranquilidad y opciones seguras</strong>. Estoy aquí para resolver tus dudas y acompañarte.»",
        "fuentes": "ESMO Essentials in Gynaecological Tumours (2024) · Atlas de Oncología Ginecológica (UNAM).",
        "caption": """¿Te pidieron una colposcopia y sentiste nervios o incertidumbre? 🤍 Desliza para entender paso a paso en qué consiste.

La colposcopia es un estudio sencillo, seguro y ambulatorio (dura entre 10 y 15 minutos) en el que observamos el cuello uterino con una lupa especializada con luz. El colposcopio no entra a tu cuerpo y nos permite ver detalles que no se aprecian a simple vista.

✨ Algo muy importante: un Papanicolaou o una prueba de VPH alterada NO significa automáticamente cáncer. En la mayoría de los casos señala inflamación o lesiones premalignas que podemos vigilar o tratar a tiempo con mucha tranquilidad.

Si te recomendaron una colposcopia, tienes dudas sobre un resultado previo o deseas una valoración especializada, será un gusto acompañarte en consulta presencial en WTC CDMX o en modalidad de Consulta Virtual.

📩 Agenda tu consulta — encuentras todos los datos de contacto en la bio de @dracynthiareyes.

📚 Fuentes clínicas: ESMO Essentials in Gynaecological Tumours (2024) y Atlas de Oncología Ginecológica (UNAM).
ℹ️ Contenido educativo · No sustituye una consulta médica personalizada.

#OncoUpdates #DraCynthiaReyes #GinecologiaOncologica #Colposcopia #PrevencionCervical #VPH #Papanicolaou #SaludFemenina #GinecologiaCDMX #WTCCDMX""",
    },
    {
        "numero": 10,
        "categoria": "Salud Ovárica",
        "paleta": "azul_clinico",
        "out_dir": ONCO_DIR / "entregas" / "10-ovario-quiste-valoracion" / "carrusel",
        "s1_title_html": "¿Te detectaron un <em>quiste en el ovario</em> en tu ultrasonido?",
        "s1_hand": "«¿Necesito cirugía? ¿Puede ser malo?»",
        "s2_title_html": "Respira tranquila: muchos quistes son <em>funcionales y benignos</em>.",
        "s2_sub_html": "Durante la edad fértil, el ovario forma pequeños sacos con líquido cada ciclo menstrual; <strong>la mayoría desaparecen solos</strong> en pocas semanas.",
        "s2_tag_left": "Ovario y ciclo normal",
        "s2_tag_right": "Quiste simple con líquido",
        "s3_title": "¿Cómo evaluamos un quiste?",
        "s3_sub": "Cada caso se estudia de forma personalizada",
        "s3_steps": [
            {
                "titulo": "Ultrasonido pélvico o transvaginal detallado",
                "texto": "Analizamos su tamaño, si contiene solo líquido o zonas sólidas, y su flujo sanguíneo.",
            },
            {
                "titulo": "Historia clínica y etapa de la vida",
                "texto": "Evaluamos tu edad, si ya pasaste la menopausia, tus síntomas y tus antecedentes familiares.",
            },
            {
                "titulo": "Estudios complementarios si hace falta",
                "texto": "En casos específicos se solicitan marcadores en sangre o imagen avanzada para decidir el mejor plan.",
            },
        ],
        "s4_eyebrow": "La pregunta clave",
        "s4_title_html": "¿Todos los quistes ováricos requieren <em>cirugía</em>?",
        "s4_sub": "Te explico cuándo solo se vigilan y cuándo valorar →",
        "s5_answer": "¡No todos!",
        "s5_lead_html": "Los quistes simples y pequeños en mujeres jóvenes suelen requerir <strong>solo vigilancia con ultrasonido</strong>. Pero ciertas características sí ameritan valoración por ginecología oncológica.",
        "s5_card_title": "¿Cuándo conviene valoración oncológica?",
        "s5_bullets_html": [
            "<strong>Quistes complejos o persistentes</strong> que no desaparecen o crecen con el tiempo.",
            "<strong>Masas ováricas después de la menopausia</strong>, aunque no causen dolor.",
            "<strong>Síntomas persistentes</strong> como inflamación abdominal, dolor pélvico o llenura rápida.",
        ],
        "s5_note": "Tener un quiste en el ovario no equivale automáticamente a cáncer, pero valorarlo a tiempo te da seguridad.",
        "s6_quote_html": "«Evaluar tu ultrasonido con calma nos permite elegir el <strong>manejo más seguro</strong>, evitando cirugías innecesarias o actuando a tiempo.»",
        "fuentes": "Guías NCCN de Cáncer de Ovario (2027) · ESMO Essentials in Gynaecological Tumours (2024).",
        "caption": """¿Te reportaron un quiste en el ovario en un ultrasonido y te preocupaste? 🩵 Desliza para entender cuándo solo se vigila y cuándo conviene una valoración especializada.

La gran mayoría de los quistes ováricos en edad reproductiva son funcionales y benignos —es decir, forman parte del ciclo menstrual y desaparecen por sí solos en pocos meses.

🔎 Sin embargo, cuando un quiste es complejo, persiste o crece en el seguimiento, o aparece después de la menopausia, la valoración por una ginecóloga oncóloga permite estudiarlo con precisión y definir si solo requiere vigilancia o el abordaje quirúrgico más seguro.

Recuerda: un hallazgo en ultrasonido no equivale automáticamente a cáncer, pero sí merece una interpretación clara y oportuna.

📩 Agenda tu consulta presencial en WTC CDMX o en modalidad Virtual — encuentra los datos de contacto en la bio de @dracynthiareyes.

📚 Fuentes clínicas: Guías NCCN de Cáncer de Ovario (2027) y ESMO Essentials in Gynaecological Tumours (2024).
ℹ️ Contenido educativo · No sustituye una consulta médica personalizada.

#OncoUpdates #DraCynthiaReyes #GinecologiaOncologica #QuisteOvarico #SaludOvarica #UltrasonidoPelvico #SaludFemenina #GinecologiaCDMX #WTCCDMX""",
    },
    {
        "numero": 11,
        "categoria": "Salud Endometrial",
        "paleta": "lila_ciruela",
        "out_dir": ONCO_DIR / "entregas" / "11-endometrio-minima-invasion" / "carrusel",
        "s1_title_html": "¿Sabías que muchas cirugías ginecológicas hoy son de <em>mínima invasión</em>?",
        "s1_hand": "«¿Es igual de segura que una cirugía abierta?»",
        "s2_title_html": "Alta precisión con <em>incisiones milimétricas</em>.",
        "s2_sub_html": "A través de una pequeña cámara de alta definición (laparoscopia), trabajamos con <strong>visión ampliada y delicadeza</strong> sin necesidad de grandes heridas.",
        "s2_tag_left": "Cámara laparoscópica",
        "s2_tag_right": "Incisiones milimétricas",
        "s3_title": "¿Cuáles son sus beneficios?",
        "s3_sub": "Cuando la paciente es candidata adecuada",
        "s3_steps": [
            {
                "titulo": "Menor dolor después de la cirugía",
                "texto": "Al evitar incisiones amplias, el malestar postoperatorio suele ser mucho menor.",
            },
            {
                "titulo": "Recuperación más rápida y segura",
                "texto": "Estancia hospitalaria más breve y regreso más pronto a tus actividades cotidianas.",
            },
            {
                "titulo": "Misma seguridad oncológica",
                "texto": "En etapas tempranas de cáncer de endometrio y patologías seleccionadas, ofrece resultados equivalentes.",
            },
        ],
        "s4_eyebrow": "Importante aclarar",
        "s4_title_html": "¿Todas las pacientes son candidatas a <em>laparoscopia</em>?",
        "s4_sub": "Conoce cómo se elige la mejor técnica para ti →",
        "s5_answer": "Cada caso es único",
        "s5_lead_html": "La cirugía de mínima invasión es el estándar en <strong>cáncer de endometrio en etapas tempranas</strong> y diversas patologías pélvicas, siempre que sea oncológicamente segura.",
        "s5_card_title": "¿Qué evaluamos antes de elegir la técnica?",
        "s5_bullets_html": [
            "<strong>Tipo y etapa del diagnóstico</strong> para garantizar un tratamiento completo y seguro.",
            "<strong>Tamaño de la lesión y estudios de imagen</strong> previos a la intervención.",
            "<strong>Tu historial médico y cirugías previas</strong> para cuidar tu seguridad en todo momento.",
        ],
        "s5_note": "La mejor cirugía no es la más pequeña, sino la más segura y efectiva para tu diagnóstico específico.",
        "s6_quote_html": "«Si ya tienes un diagnóstico o buscas una <strong>segunda opinión quirúrgica</strong>, evaluamos juntas la opción más segura para ti.»",
        "fuentes": "Guías NCCN de Neoplasias Uterinas (2027) · ESMO Essentials in Gynaecological Tumours (2024).",
        "caption": """Cuando escuchamos la palabra “cirugía”, es natural sentir temor por el dolor o el tiempo de recuperación 💜 Desliza para conocer cómo funciona la cirugía de mínima invasión en ginecología oncológica.

Hoy en día, en etapas tempranas de cáncer de endometrio y diversas patologías ginecológicas seleccionadas, el abordaje laparoscópico ofrece la misma seguridad oncológica con incisiones muy pequeñas, menos dolor postoperatorio y una recuperación más ágil.

✨ Eso sí: cada paciente es única. Elegir entre mínima invasión o cirugía abierta siempre depende de tus estudios, tu diagnóstico exacto y lo que brinde mayor seguridad para tu salud.

Si ya cuentas con un diagnóstico o deseas una segunda opinión quirúrgica especializada, será un gusto orientarte con claridad en consulta presencial en WTC CDMX o Consulta Virtual.

📩 Agenda tu consulta — encuentras los datos de contacto en la bio de @dracynthiareyes.

📚 Fuentes clínicas: Guías NCCN de Neoplasias Uterinas (2027) y ESMO Essentials in Gynaecological Tumours (2024).
ℹ️ Contenido educativo · No sustituye una consulta médica personalizada.

#OncoUpdates #DraCynthiaReyes #GinecologiaOncologica #CirugiaDeMinimaInvasion #Laparoscopia #CancerDeEndometrio #SaludFemenina #GinecologiaCDMX #WTCCDMX""",
    },
]


def main() -> None:
    for spec in ENTREGAS_PRUEBA:
        jpgs = generar_carrusel(spec)
        print(f"[OK] Entrega {spec['numero']:02d} ({spec['paleta']}): {len(jpgs)} láminas JPEG generadas en {spec['out_dir']}")


if __name__ == "__main__":
    main()
