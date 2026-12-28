# Resumen de conversación y estado del proyecto — OncoUpdates

**Última actualización:** 27 de diciembre de 2026  
**Objetivo:** Crear y automatizar la generación y publicación de contenido educativo (**OncoUpdates**) en Instagram (`@dracynthiareyes`) y Página de Facebook de la Dra. Cynthia Reyes López, 3 veces por semana (lunes, miércoles y viernes a las 09:17 AM CDMX), basado en sus guías clínicas oficiales.

---

## 1. Decisiones tomadas
1. **Nombre de la serie:** Se usa **`OncoUpdates`** (y `#OncoUpdates`) por indicación de la Dra. Cynthia.
2. **Formatos coexistentes aprobados (1080×1350 px, 4:5, `.jpg`):**
   - **Formato clásico (1 imagen):** Infografía vertical en 4 layouts (`grid_2x2`, `steps_3`, `myth_reality`, `checklist`) generada por `onco-updates/motor/plantillas.py`. Se mantiene 100% intacto como opción/respaldo.
   - **Nuevo formato carrusel narrativo (6 láminas editoriales ilustradas):** Generado por `onco-updates/motor/carrusel.py`, inspirado en un estilo de dibujo limpio y cálido pero con identidad 100% propia de la Dra. Cynthia (tinta en tono oscuro de cada paleta, acentos dorados, diagramas anatómicos amigables y avatar ilustrado oficial de la Dra. con sus rasgos y lentes carey en `onco-updates/motor/assets/dra_cynthia_avatar.jpg`).
3. **Adopción oficial del formato carrusel (27 de diciembre de 2026):**
   - Tras la buena recepción de la semana de prueba (#09–#11), se adopta el **carrusel ilustrado de 6 láminas** como formato predeterminado para todas las entregas a partir de la **#15 (lunes 28 dic 2026)**, conservando `plantillas.py` (`--formato clasico`) intacto como respaldo.
   - `carrusel.py` ahora soporta las 5 paletas oficiales y funciona tanto en macOS como en Linux (GitHub Actions); `generar_carrusel_ai.py` automatiza guion + 3 ilustraciones con Gemini (`gemini-helium` + `gemini-nano-banana-2.1`) en `oncoupdates-generar-lote.yml`.
4. **Elementos obligatorios en cada entrega:**
   - Identidad visual alineada con `index.html`, monograma `assets/logo-cr.png`, sello `OncoUpdates · XX`, handle `@dracynthiareyes`, CTA **Agenda tu consulta · Datos de contacto en la bio** y **fuentes clínicas exactas** (en el bloque final de la Lámina 6 del carrusel o al pie de la infografía clásica) + caption en `caption.md`.
5. **Canales y horario:** Publicación automática vía **Meta Graph API (`v21.0`)** y **GitHub Actions** en **Instagram** y **Página de Facebook** los **lunes, miércoles y viernes a las 09:17 AM CDMX (`America/Mexico_City`)**.

---

## 2. Trabajo completado
1. **Motor reutilizable (`onco-updates/motor/`):**
   - `paletas.py` — 5 paletas oficiales (`rosa_guinda`, `azul_clinico`, `blanco_rosa`, `lila_ciruela`, `marfil_dorado`) y 7 categorías temáticas.
   - `plantillas.py` — Generador HTML/CSS (`1080×1350`) del formato clásico de 1 imagen + `caption.md`.
   - `generar.py` y `recargar_banco.py` — CLI para generar entregas clásicas y recargar automáticamente `banco_temas.json` con Gemini.
   - `carrusel.py` — Generador de carruseles narrativos de 6 láminas (`1080×1350` en JPEG calidad 92) con muestreo automático del color de fondo de cada ilustración para fusión sin costuras.
   - `assets/dra_cynthia_avatar.jpg` — Avatar editorial ilustrado maestro de la Dra. Cynthia (rasgos ajustados + lentes carey).
   - `publicar_ig.py` — Publicador dual actualizado:
     - Si la entrega tiene `imagenes_relativas` (≥2): publica **carrusel nativo (`CAROUSEL`) en Instagram** y **publicación multi-foto ordenada (`attached_media[0..N]`) en Página de Facebook**, respetando exactamente el orden `01 → 06`.
     - Si solo tiene `imagen_relativa`: publica infografía clásica de 1 imagen en IG y FB sin cambios.
   - `.github/workflows/oncoupdates-publish.yml` — Workflow activo con `cron: "17 15 * * 1,3,5"` y `workflow_dispatch`.

2. **Estado de publicaciones en `onco-updates/historial.json`:**
   - **Entregas 01 a 08 (`publicadas` del 25 nov al 11 dic 2026):** Todas publicadas exitosamente en Instagram (y desde la 04 también en Página de Facebook) en formato clásico; entregas 05 a 08 salieron puntualmente a las **09:17 AM CDMX**.
   - **Semana de prueba en formato carrusel (programadas y subidas a `main`):**
     - **09 — Lunes 14 dic 2026 (`programada` · `carrusel` · `rosa_guinda`):** *¿Qué es una colposcopia? Infección por VPH y prevención cervical* (`onco-updates/entregas/09-vph-colposcopia-lesiones/carrusel/`).
     - **10 — Miércoles 16 dic 2026 (`programada` · `carrusel` · `azul_clinico`):** *Quistes ováricos: cuándo requieren valoración oncológica* (`onco-updates/entregas/10-ovario-quiste-valoracion/carrusel/`).
     - **11 — Viernes 18 dic 2026 (`programada` · `carrusel` · `lila_ciruela`):** *Cirugía de mínima invasión en ginecología oncológica* (`onco-updates/entregas/11-endometrio-minima-invasion/carrusel/`).
   - **Siguiente entrega clásica de respaldo:**
     - **12 — Lunes 21 dic 2026 (`programada` · formato clásico · `azul_clinico`):** *Cuidado del tracto genital inferior y factores modificables*.

---

## 3. Próximos pasos (para retomar en cualquier computadora)
1. **Validar la publicación del lunes 14 dic (Entrega 09):**
   - Confirmar a las ~09:20 AM CDMX que el carrusel de 6 láminas se publicó correctamente en orden `01 → 06` tanto en Instagram (`@dracynthiareyes`) como en la Página de Facebook.
2. **Evaluar resultados tras la semana de prueba (después del viernes 18 dic):**
   - Comparar métricas (alcance, guardados, compartidos, mensajes) de las entregas **09–11 (carrusel)** frente a las **05–08 (clásico)**.
   - Decidir si a partir de la Entrega 12 (lunes 21 dic) se migra a carruseles, se combina (ej. 1 carrusel + 2 infografías clásicas por semana) o se regresa al formato clásico.
3. **Renovación del token de Meta (antes del ~23 de enero de 2027):**
   - El token actual de 60 días (generado el 24 nov 2026) debe renovarse antes de vencer o sustituirse en GitHub Secrets por un **token permanente de Usuario del Sistema** desde `business.facebook.com/settings/system-users`.

---

## 4. Nota sobre trabajar en otra computadora (carpetas no subidas a GitHub)
En `.gitignore` están excluidas **`docs/`** y **`manuales/`** para no subir documentos personales ni PDFs pesados a GitHub Pages:
- **Sin `docs/`:** No hay problema para continuar; las credenciales y datos públicos de la Dra. ya están en `index.html`.
- **Con/sin `manuales/`:** Para los temas base alcanza con `data/tarjetas.json` y `onco-updates/banco_temas.json` (ambos en GitHub). Para nuevos temas directamente desde los PDFs originales (NCCN, ESMO, OMS, Atlas UNAM), conviene mantener `manuales/` sincronizado fuera de GitHub.
- **Nota sobre GitHub:** Los secretos `IG_USER_ID`, `IG_ACCESS_TOKEN`, `FB_PAGE_ID` y `FB_PAGE_ACCESS_TOKEN` viven en GitHub Actions; no hace falta reconfigurarlos en otra computadora salvo para pruebas locales con `.env`.
