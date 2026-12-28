# AGENTS.md — Proyecto Dra. Cynthia Reyes López

Instrucciones y contexto operativo para agentes de IA que trabajen en este repositorio (sitio web + generación automatizada de contenido **OncoUpdates** para Instagram).

---

## 1. Contexto del proyecto

- **Especialista:** Dra. Cynthia Reyes López — Ginecología, Obstetricia y Ginecología Oncológica (certificada por CONACEM).
- **Consultorio:** World Trade Center Ciudad de México (Piso 34, Consultorio 28) y modalidad de Consulta Virtual.
- **Instagram:** `@dracynthiareyes`
- **Sitio web:** `index.html` (publicado en GitHub Pages: `https://dracynthiareyes.com/`).
- **Archivos clave del repositorio:**
  - `index.html` — Sitio web oficial y fuente de verdad de colores, credenciales y datos de contacto.
  - `data/tarjetas.json` — Resumen curado de temas oncológicos ginecológicos con sus fuentes clínicas exactas (sí está en GitHub).
  - `assets/logo-cr.png` — Monograma oficial (usado en las infografías).
  - `onco-updates/` — Motor (`motor/`: `generar.py`, `plantillas.py`, `paletas.py`, `carrusel.py`, `publicar_ig.py`, `recargar_banco.py`, `assets/dra_cynthia_avatar.jpg`), `historial.json`, `banco_temas.json`, pilotos (`piloto-01-*`, `piloto-02-*`, `piloto-03-carrusel-colposcopia`) y entregas (`entregas/`) de la serie **OncoUpdates**.
  - `fotos-profesionales/` — Automatización de fotos profesionales desde Google Drive (`motor/publicar_foto.py`, `historial.json`, `CONFIGURACION.md`, `publicadas/`) para **martes y jueves a las 09:17 AM CDMX** en Instagram y Facebook usando Gemini Vision (`gemini-4-hydrogen`).
  - `.github/workflows/oncoupdates-publish.yml` — Workflow de GitHub Actions para publicación automática de **OncoUpdates** (lunes, miércoles y viernes).
  - `.github/workflows/fotos-profesionales-publish.yml` — Workflow de GitHub Actions para publicación automática de **Fotos Profesionales** desde Google Drive (martes y jueves, LIFO: foto más reciente primero).
  - `docs/` y `manuales/` — **Carpetas locales excluidas en `.gitignore`** (NO subir a GitHub). Contienen constancias/CV (`docs/`) y guías clínicas PDF como NCCN 2025–2027, ESMO 2024, OMS y Atlas UNAM (`manuales/`).

---

## 2. Reglas de la serie **OncoUpdates** (Instagram)

### Nombre oficial
- Usar siempre **`OncoUpdates`** (con esa capitalización exacta) y el hashtag **`#OncoUpdates`**.
- **No** usar "Onco Tips" ni variantes.

### Frecuencia y rotación
- **Cadencia:** 3 publicaciones por semana (**lunes, miércoles y viernes a las 09:17 AM hora CDMX**, `America/Mexico_City`, vía GitHub Actions `workflow_dispatch` disparado por **`cron-job.org`** — pendiente de configurar — con `cron: "17 15 * * 1,3,5"` como respaldo).
- **Rotación de temas:** Llevar control en `onco-updates/historial.json` (ya activo; usar `onco-updates/motor/generar.py` para nuevas entregas) para rotar sin repetir entre:
  1. Patología mamaria (NCCN Mama / OMS)
  2. Cérvix, VPH y colposcopia (ESMO 2024 / Atlas UNAM)
  3. Cáncer de ovario y señales de alerta (NCCN Ovario / ESMO 2024)
  4. Endometrio / neoplasias uterinas (NCCN Útero / ESMO 2024)
  5. Vulva y vagina (NCCN Vulva y Vagina)
  6. Prevención, tamizaje y genética (BRCA, Síndrome de Lynch)
  7. Confianza, segunda opinión y credenciales de la Dra.

### Rotación de paletas de color y diseño
Nunca repetir la misma paleta en dos publicaciones consecutivas. Rotar entre estas paletas armoniosas con la marca:
1. **Rosa & Guinda:** fondo `#FDF4F7`, acento `#C83E72`, oscuro `#6B1737`, detalles dorados `#C99A3B`.
2. **Azul Clínico (paleta `clinical` de `index.html`):** fondo `#EFFAFC`, acento `#0E7C8B` / `#1499AB`, oscuro `#0A3944`, detalles dorados `#C99A3B`.
3. **Blanco Editorial & Rosa Suave:** fondo `#FFFFFF`, acento `#FDE4EE` / `#C83E72`, oscuro `#4D0F2B`.
4. **Lila & Ciruela:** fondo `#F8F4FC`, acento `#7C4D9E`, oscuro `#4A2566`, detalles dorados `#C99A3B`.
5. **Marfil / Crema & Guinda Dorado:** fondo `#FCF9F4`, acento `#A87B32`, oscuro `#6B1737`.

### Formatos disponibles (coexistentes)
El motor soporta **dos formatos sin sobrescribirse entre sí** (controlados por `imagen_relativa` vs. `imagenes_relativas` en `onco-updates/historial.json` y detectados automáticamente por `onco-updates/motor/publicar_ig.py`). **Formato predeterminado oficial desde la Entrega #15 (28 dic 2026): Carrusel narrativo editorial de 6 láminas** (`--formato carrusel` en `generar.py lote-semanal`, con respaldo intacto en `--formato clasico`):

1. **Infografía clásica (1 imagen · `onco-updates/motor/plantillas.py`):**
   - Alternar estructuras visuales (`grid_2x2`, `steps_3`, `myth_reality`, `checklist`).
2. **Carrusel narrativo editorial (6 láminas · `onco-updates/motor/carrusel.py`):**
   - Estilo de ilustración editorial limpia con trazos en tinta del color oscuro de la paleta (nunca negro duro), rellenos mate suaves, acentos dorados (`#C99A3B`) y fondo plano empatado al píxel con cada ilustración.
   - **Estructura narrativa de 6 láminas:**
     1. Gancho empático (pregunta cercana + reacción en letra manuscrita + ilustración de paciente).
     2. Definición sencilla + diagrama médico/anatómico amigable y no intimidante.
     3. Cómo funciona / beneficios (motivo circular editorial + 3 pasos numerados).
     4. Pausa tipográfica sobre fondo oscuro de la paleta (*pattern interrupt*).
     5. Claridad clínica e indicaciones (respuesta directa + 3 viñetas + nota empática).
     6. Cierre de autoridad con el **avatar ilustrado maestro de la Dra. Cynthia** (`onco-updates/motor/assets/dra_cynthia_avatar.jpg`, con sus rasgos y lentes carey) + globo de diálogo + CTA + **bloque destacado de fuentes clínicas** y aviso educativo.
   - **Publicación automática:** En Instagram se publica como carrusel nativo (`media_type=CAROUSEL`) y en Página de Facebook como publicación multi-foto ordenada (`attached_media[0..5]`), respetando siempre el orden `01 → 06`.

### Requisitos obligatorios en cada entrega visual
- **Formato de salida:** `1080×1350 px` (relación 4:5 ideal para feed de Instagram), exportado a **JPEG (`.jpg`)** para compatibilidad directa con Instagram Graph API.
- **Elementos fijos:**
  - Etiqueta `OncoUpdates · XX` + categoría del tema.
  - Logo circular `assets/logo-cr.png`.
  - Usuario `@dracynthiareyes` y subtítulo profesional (`Dra. Cynthia Reyes López · Ginecología Oncológica (CONACEM) · WTC CDMX y Consulta Virtual`).
  - Llamado a la acción visible: **Agenda tu consulta · WhatsApp 55 8006 5948 o DM**.
  - **Fuentes clínicas exactas** visibles (al pie de la infografía clásica o en el bloque de cierre de la Lámina 6 del carrusel) + nota breve (*Contenido educativo · No sustituye consulta médica*).
- **Renderizado recomendado:** Generar HTML/CSS autocontenido, renderizar con Chrome headless y convertir a `.jpg` para garantizar cero errores tipográficos en términos médicos:
  ```bash
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    --headless=new --disable-gpu --no-sandbox \
    --user-data-dir=/tmp/chrome-infografia --hide-scrollbars \
    --window-size=1080,1350 --force-device-scale-factor=1 \
    --screenshot="ruta/salida.png" "file:///ruta/absoluta/infografia.html"
  ```
  *(Verificar siempre las imágenes renderizadas para asegurar que no haya texto cortado, desbordes ni costuras visibles en ilustraciones).*

### Requisitos obligatorios en cada texto (caption)
- Tono empático, claro, riguroso y accesible para pacientes (sin alarmismo).
- Aclarar cuando aplique que tener síntomas no equivale automáticamente a cáncer, pero amerita valoración oportuna.
- Invitar siempre a **agendar consulta** (presencial en WTC CDMX o virtual) por **WhatsApp al 55 8006 5948 o por mensaje directo** (no usar "datos de contacto en la bio").
- Incluir la **fuente clínica exacta** y breve aviso informativo.
- Hashtags relevantes empezando por `#OncoUpdates` `#DraCynthiaReyes` `#GinecologiaOncologica`.

---

## 3. Reglas de seguridad y privacidad
- **Nunca** agregar `docs/` ni `manuales/` al control de versiones ni quitarlos de `.gitignore`.
- No exponer credenciales, tokens de Meta/WhatsApp/Instagram ni archivos `.env` en el repositorio.
