#!/usr/bin/env python3
"""Construye y renderiza el carrusel piloto de 6 láminas (1080x1350 px):
'¿Qué es una colposcopia?' — Serie OncoUpdates (Dra. Cynthia Reyes López).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parents[1]
HTML_DIR = BASE_DIR / "html"
IMG_DIR = BASE_DIR / "img"
LOGO_PATH = (REPO_ROOT / "assets" / "logo-cr.png").resolve().as_uri()
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

TOTAL_SLIDES = 6


def _dots_html(active_idx: int, dark: bool = False) -> str:
    items = []
    for i in range(1, TOTAL_SLIDES + 1):
        cls = "dot active" if i == active_idx else "dot"
        items.append(f'<span class="{cls}"></span>')
    return "".join(items)


def _base_css(bg: str, dark: bool = False) -> str:
    text_main = "#FCF9F4" if dark else "#4D1329"
    text_muted = "#F1D4DF" if dark else "#6A364B"
    border_col = "rgba(230, 196, 120, 0.34)" if dark else "rgba(201, 154, 59, 0.34)"
    pill_bg = "rgba(255, 255, 255, 0.12)" if dark else "rgba(255, 255, 255, 0.78)"
    pill_border = "rgba(230, 196, 120, 0.42)" if dark else "rgba(107, 23, 55, 0.18)"
    pill_text = "#FCF9F4" if dark else "#6B1737"
    dot_col = "rgba(252, 249, 244, 0.28)" if dark else "rgba(107, 23, 55, 0.20)"
    dot_active = "#E5C272" if dark else "#C83E72"
    footer_col = "#F1D4DF" if dark else "#6B1737"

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
      box-shadow: 0 4px 14px rgba(107, 23, 55, 0.10);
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


def _wrap_slide(idx: int, bg: str, extra_css: str, body_html: str, dark: bool = False, custom_footer: str | None = None) -> str:
    footer_html = custom_footer if custom_footer is not None else f"""
    <footer class="footer">
      <div class="brand-mini">
        <div class="logo-circle"><img src="{LOGO_PATH}" alt="Logo CR"></div>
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
    {_base_css(bg, dark=dark)}
    {extra_css}
  </style>
</head>
<body>
  <div class="canvas">
    <div class="frame"></div>
    <header class="topbar">
      <div class="series-pill"><span class="series-dot"></span>OncoUpdates · Prevención Cervical</div>
      <div class="progress">
        <span class="slide-num">0{idx} / 0{TOTAL_SLIDES}</span>
        <div class="dots">{_dots_html(idx, dark=dark)}</div>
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


def build_slides() -> list[tuple[str, str]]:
    img1 = (IMG_DIR / "slide1_paciente.jpg").resolve().as_uri()
    img2 = (IMG_DIR / "slide2_colposcopio.jpg").resolve().as_uri()
    img3 = (IMG_DIR / "slide3_pasos.jpg").resolve().as_uri()
    img6 = (IMG_DIR / "slide6_doctora.jpg").resolve().as_uri()

    slides: list[tuple[str, str]] = []

    # ── LÁMINA 1: Gancho empático ──
    s1_css = """
    .s1-title {
      font-size: 62px;
      line-height: 1.13;
      font-weight: 700;
      text-align: center;
      color: #54122B;
      max-width: 880px;
      margin-bottom: 22px;
    }
    .s1-title em {
      color: #B82E63;
      font-style: italic;
    }
    .s1-hand {
      font-family: "Bradley Hand", "Noteworthy", "Georgia", cursive;
      font-size: 34px;
      color: #7D294A;
      background: rgba(252, 249, 244, 0.72);
      border: 1.5px dashed rgba(184, 46, 99, 0.35);
      padding: 12px 30px;
      border-radius: 999px;
      margin-bottom: 14px;
    }
    .s1-art {
      width: 630px;
      height: 630px;
      object-fit: contain;
      margin-top: 4px;
    }
    """
    s1_body = f"""
      <h1 class="serif s1-title">¿Te pidieron una <em>colposcopia</em> y te dio nervios?</h1>
      <div class="s1-hand">«¿Me va a doler? ¿Significa cáncer?»</div>
      <img class="art-soft s1-art" src="{img1}" alt="Paciente con dudas sobre colposcopia" />
    """
    slides.append(("lamina_01", _wrap_slide(1, "#F3DDE2", s1_css, s1_body)))

    # ── LÁMINA 2: Definición visual + colposcopio ──
    s2_css = """
    .s2-title {
      font-size: 52px;
      line-height: 1.16;
      font-weight: 700;
      text-align: center;
      color: #54122B;
      max-width: 890px;
      margin-bottom: 20px;
    }
    .s2-title em {
      color: #B82E63;
      font-style: italic;
    }
    .s2-sub {
      font-size: 27px;
      line-height: 1.42;
      text-align: center;
      color: #633043;
      max-width: 840px;
      margin-bottom: 24px;
    }
    .s2-sub strong {
      color: #54122B;
      font-weight: 700;
    }
    .s2-art-wrap {
      width: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
    }
    .s2-art {
      width: 860px;
      height: 620px;
      object-fit: contain;
    }
    .s2-captions {
      width: 780px;
      display: flex;
      justify-content: space-between;
      padding: 0 28px;
      margin-top: -12px;
    }
    .s2-tag {
      font-size: 20px;
      font-weight: 600;
      color: #6B1737;
      background: rgba(252, 249, 244, 0.85);
      border: 1.2px solid rgba(201, 154, 59, 0.45);
      padding: 8px 20px;
      border-radius: 999px;
    }
    """
    s2_body = f"""
      <h1 class="serif s2-title">Respira tranquila: es una <em>mirada con lupa</em> al cuello uterino.</h1>
      <p class="s2-sub">El colposcopio <strong>no entra a tu cuerpo</strong>; es un microscopio con luz suave que permite observar detalles invisibles a simple vista.</p>
      <div class="s2-art-wrap">
        <img class="art-soft s2-art" src="{img2}" alt="Ilustración de colposcopio y cuello uterino" />
        <div class="s2-captions">
          <span class="s2-tag">Colposcopio con luz</span>
          <span class="s2-tag">Enfoque en cuello uterino</span>
        </div>
      </div>
    """
    slides.append(("lamina_02", _wrap_slide(2, "#F4DEE3", s2_css, s2_body)))

    # ── LÁMINA 3: ¿Cómo es el estudio? (3 pasos) ──
    s3_css = """
    .s3-title {
      font-size: 56px;
      line-height: 1.12;
      font-weight: 700;
      text-align: center;
      color: #6B1737;
      margin-bottom: 12px;
    }
    .s3-sub {
      font-size: 22px;
      font-weight: 600;
      color: #8E6424;
      background: rgba(201, 154, 59, 0.13);
      border: 1.2px solid rgba(201, 154, 59, 0.36);
      padding: 8px 24px;
      border-radius: 999px;
      margin-bottom: 12px;
    }
    .s3-art-box {
      width: 420px;
      height: 250px;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      margin: 12px 0 20px 0;
    }
    .s3-art {
      width: 440px;
      height: 440px;
      object-fit: contain;
    }
    .steps {
      width: 100%;
      max-width: 880px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }
    .step-card {
      display: flex;
      align-items: center;
      gap: 24px;
      background: #FFFFFF;
      border: 1.5px solid rgba(201, 154, 59, 0.32);
      border-radius: 22px;
      padding: 22px 28px;
      box-shadow: 0 8px 24px rgba(107, 23, 55, 0.05);
    }
    .step-num {
      flex-shrink: 0;
      width: 58px;
      height: 58px;
      border-radius: 50%;
      background: linear-gradient(135deg, #6B1737 0%, #9E2656 100%);
      color: #FCF9F2;
      font-family: "Georgia", serif;
      font-size: 26px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      border: 2px solid #E5C272;
    }
    .step-text h2 {
      font-size: 24px;
      font-weight: 700;
      color: #6B1737;
      margin-bottom: 4px;
    }
    .step-text p {
      font-size: 22px;
      line-height: 1.36;
      color: #5C3344;
    }
    """
    s3_body = f"""
      <h1 class="serif s3-title">¿Cómo es el estudio?</h1>
      <div class="s3-sub">Dura entre 10 y 15 minutos en consultorio</div>
      <div class="s3-art-box"><img class="art-soft s3-art" src="{img3}" alt="Lupa colposcópica editorial" /></div>
      <div class="steps">
        <div class="step-card">
          <div class="step-num">1</div>
          <div class="step-text">
            <h2>Exploración muy similar a un Papanicolaou</h2>
            <p>Se coloca un espejo vaginal con suavidad para visualizar el cuello uterino.</p>
          </div>
        </div>
        <div class="step-card">
          <div class="step-num">2</div>
          <div class="step-text">
            <h2>Soluciones suaves para resaltar detalles</h2>
            <p>Se aplican líquidos especiales que ayudan a identificar cualquier zona con cambios celulares.</p>
          </div>
        </div>
        <div class="step-card">
          <div class="step-num">3</div>
          <div class="step-text">
            <h2>Biopsia dirigida solo si es necesaria</h2>
            <p>Si se observa un área distinta, se toma una pequeña muestra para confirmarla con precisión.</p>
          </div>
        </div>
      </div>
    """
    slides.append(("lamina_03", _wrap_slide(3, "#FCF9F2", s3_css, s3_body)))

    # ── LÁMINA 4: Pausa tipográfica (Guinda profundo) ──
    s4_css = """
    .s4-eyebrow {
      font-size: 22px;
      font-weight: 600;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: #E5C272;
      margin-bottom: 34px;
    }
    .s4-title {
      font-size: 76px;
      line-height: 1.15;
      font-weight: 700;
      text-align: center;
      color: #FCF9F4;
      max-width: 860px;
      margin-bottom: 44px;
    }
    .s4-title em {
      color: #F6C6D8;
      font-style: italic;
    }
    .s4-line {
      width: 110px;
      height: 3px;
      background: linear-gradient(90deg, transparent, #E5C272, transparent);
      margin-bottom: 30px;
    }
    .s4-sub {
      font-size: 26px;
      color: #F1D4DF;
      font-weight: 500;
    }
    """
    s4_body = """
      <div class="s4-eyebrow">La duda más frecuente</div>
      <h1 class="serif s4-title">¿Un Papanicolaou alterado significa <em>cáncer</em>?</h1>
      <div class="s4-line"></div>
      <p class="s4-sub">Te lo explico con calma en la siguiente lámina →</p>
    """
    slides.append(("lamina_04", _wrap_slide(4, "#6B1737", s4_css, s4_body, dark=True)))

    # ── LÁMINA 5: Claridad clínica e indicaciones ──
    s5_css = """
    .s5-wrap {
      width: 100%;
      max-width: 880px;
      display: flex;
      flex-direction: column;
      gap: 28px;
    }
    .s5-answer {
      font-size: 66px;
      line-height: 1.08;
      font-weight: 700;
      color: #B82E63;
    }
    .s5-lead {
      font-size: 31px;
      line-height: 1.42;
      color: #4D1329;
      font-weight: 500;
    }
    .s5-lead strong {
      color: #6B1737;
      font-weight: 700;
    }
    .s5-card {
      background: #FFFFFF;
      border: 1.5px solid rgba(201, 154, 59, 0.38);
      border-radius: 26px;
      padding: 36px 40px;
      box-shadow: 0 10px 28px rgba(107, 23, 55, 0.06);
      display: flex;
      flex-direction: column;
      gap: 22px;
    }
    .s5-card-title {
      font-size: 20px;
      font-weight: 700;
      letter-spacing: 0.10em;
      text-transform: uppercase;
      color: #9A7026;
    }
    .s5-list {
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }
    .s5-list li {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      font-size: 25px;
      line-height: 1.38;
      color: #4D1329;
    }
    .s5-check {
      flex-shrink: 0;
      width: 34px;
      height: 34px;
      border-radius: 50%;
      background: #F6DCE6;
      color: #6B1737;
      font-weight: 700;
      font-size: 20px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: 2px;
    }
    .s5-note {
      font-size: 23px;
      line-height: 1.42;
      color: #6A364B;
      border-left: 4px solid #C99A3B;
      padding-left: 20px;
      font-style: italic;
    }
    """
    s5_body = """
      <div class="s5-wrap">
        <h1 class="serif s5-answer">¡No necesariamente!</h1>
        <p class="s5-lead">En la mayoría de los casos señala <strong>inflamación o lesiones premalignas por VPH</strong> que pueden vigilarse o tratarse a tiempo, antes de que avancen.</p>
        <div class="s5-card">
          <div class="s5-card-title">¿Cuándo se recomienda una colposcopia?</div>
          <ul class="s5-list">
            <li><span class="s5-check">✓</span><span><strong>Papanicolaou o prueba de VPH</strong> con resultado alterado.</span></li>
            <li><span class="s5-check">✓</span><span><strong>Sangrado inusual</strong>, por ejemplo después de tener relaciones sexuales.</span></li>
            <li><span class="s5-check">✓</span><span><strong>Seguimiento especializado</strong> de lesiones previas del cuello uterino.</span></li>
          </ul>
        </div>
        <p class="s5-note">Un resultado alterado no es motivo de pánico: es una oportunidad valiosa para cuidar tu salud con información precisa.</p>
      </div>
    """
    slides.append(("lamina_05", _wrap_slide(5, "#FAF7EE", s5_css, s5_body)))

    # ── LÁMINA 6: Cierre con Dra. Cynthia + CTA + Fuente clínica ──
    s6_css = """
    .s6-bubble {
      position: relative;
      background: linear-gradient(135deg, #6B1737 0%, #8C214A 100%);
      color: #FCF9F4;
      border-radius: 28px;
      padding: 32px 40px;
      max-width: 860px;
      text-align: center;
      font-size: 28px;
      line-height: 1.42;
      font-weight: 500;
      box-shadow: 0 14px 32px rgba(107, 23, 55, 0.16);
      margin-bottom: 18px;
    }
    .s6-bubble strong {
      color: #F8D9E6;
      font-weight: 700;
    }
    .s6-bubble::after {
      content: "";
      position: absolute;
      bottom: -16px;
      left: 50%;
      transform: translateX(-50%);
      border-width: 18px 18px 0 18px;
      border-style: solid;
      border-color: #7E1D43 transparent transparent transparent;
    }
    .s6-art {
      width: 455px;
      height: 455px;
      object-fit: contain;
      margin: 2px 0 10px 0;
    }
    .s6-cta {
      width: 100%;
      max-width: 890px;
      background: #FFFFFF;
      border: 2px solid #C83E72;
      border-radius: 24px;
      padding: 22px 28px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      box-shadow: 0 10px 26px rgba(107, 23, 55, 0.07);
    }
    .s6-cta-left {
      display: flex;
      align-items: center;
      gap: 18px;
    }
    .s6-logo {
      width: 72px;
      height: 72px;
      border-radius: 50%;
      background: #FFFFFF;
      padding: 4px;
      border: 2px solid #C99A3B;
      flex-shrink: 0;
    }
    .s6-logo img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      border-radius: 50%;
    }
    .s6-cta-title {
      font-size: 23px;
      font-weight: 700;
      color: #6B1737;
      margin-bottom: 5px;
      white-space: nowrap;
    }
    .s6-cta-sub {
      font-size: 18.5px;
      color: #6A364B;
      line-height: 1.36;
    }
    .s6-cta-handle {
      font-size: 19px;
      font-weight: 700;
      color: #C83E72;
      background: #FDF4F7;
      border: 1.2px solid rgba(200, 62, 114, 0.28);
      padding: 9px 18px;
      border-radius: 999px;
      white-space: nowrap;
    }
    .s6-footer {
      background: rgba(107, 23, 55, 0.045);
      border: 1px solid rgba(107, 23, 55, 0.14);
      border-radius: 16px;
      padding: 14px 22px;
      text-align: center;
      font-size: 17.5px;
      line-height: 1.42;
      color: #542236;
      z-index: 2;
      margin-top: 12px;
    }
    .s6-footer strong {
      color: #6B1737;
      font-weight: 700;
    }
    .s6-disclaimer {
      display: block;
      margin-top: 4px;
      font-size: 15.5px;
      color: #7A4F60;
    }
    """
    s6_body = f"""
      <div class="s6-bubble">
        «Un diagnóstico claro a tiempo te da <strong>tranquilidad y opciones seguras</strong>. Estoy aquí para resolver tus dudas y acompañarte.»
      </div>
      <img class="art-soft s6-art" src="{img6}" alt="Dra. Cynthia Reyes López" />
      <div class="s6-cta">
        <div class="s6-cta-left">
          <div class="s6-logo"><img src="{LOGO_PATH}" alt="Logo CR"></div>
          <div>
            <div class="s6-cta-title">Agenda tu consulta · Datos de contacto en la bio</div>
            <div class="s6-cta-sub">Dra. Cynthia Reyes López · Ginecología Oncológica (CONACEM)<br>WTC CDMX y Consulta Virtual</div>
          </div>
        </div>
        <div class="s6-cta-handle">@dracynthiareyes</div>
      </div>
    """
    s6_footer = """
    <footer class="s6-footer">
      <strong>Fuentes clínicas:</strong> ESMO Essentials in Gynaecological Tumours (2024) · Atlas de Oncología Ginecológica (UNAM).
      <span class="s6-disclaimer">Contenido educativo · No sustituye una consulta médica personalizada.</span>
    </footer>
    """
    slides.append(("lamina_06", _wrap_slide(6, "#FCF9F0", s6_css, s6_body, custom_footer=s6_footer)))

    return slides


def write_caption() -> None:
    caption = """¿Te pidieron una colposcopia y sentiste nervios o incertidumbre? 🤍 Desliza para entender paso a paso en qué consiste.

La colposcopia es un estudio sencillo, seguro y ambulatorio (dura entre 10 y 15 minutos) en el que observamos el cuello uterino con una lupa especializada con luz. El colposcopio no entra a tu cuerpo y nos permite ver detalles que no se aprecian a simple vista.

✨ Algo muy importante: un Papanicolaou o una prueba de VPH alterada NO significa automáticamente cáncer. En la mayoría de los casos señala inflamación o lesiones premalignas que podemos vigilar o tratar a tiempo con mucha tranquilidad.

Si te recomendaron una colposcopia, tienes dudas sobre un resultado previo o deseas una valoración especializada, será un gusto acompañarte en consulta presencial en WTC CDMX o en modalidad de Consulta Virtual.

📩 Agenda tu consulta — encuentras todos los datos de contacto en la bio de @dracynthiareyes.

📚 Fuente clínica: ESMO Essentials in Gynaecological Tumours (2024) y Atlas de Oncología Ginecológica (UNAM).
ℹ️ Contenido educativo; no sustituye una valoración médica individualizada.

#OncoUpdates #DraCynthiaReyes #GinecologiaOncologica #Colposcopia #PrevencionCervical #VPH #Papanicolaou #SaludFemenina #GinecologiaCDMX #WTCCDMX
"""
    (BASE_DIR / "caption.md").write_text(caption, encoding="utf-8")


def main() -> None:
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    slides = build_slides()
    for name, html in slides:
        html_path = HTML_DIR / f"{name}.html"
        png_path = BASE_DIR / f"{name}.png"
        html_path.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                CHROME,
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
        print(f"Renderizado: {png_path.name}")
    write_caption()
    print("Caption generado: caption.md")


if __name__ == "__main__":
    main()
