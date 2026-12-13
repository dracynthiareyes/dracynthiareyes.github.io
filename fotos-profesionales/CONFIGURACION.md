# Guía de configuración — Fotos Profesionales (Martes y Jueves)

Automatización para publicar fotos profesionales de la Dra. Cynthia Reyes López desde **Google Drive** hacia **Instagram (`@dracynthiareyes`)** y la **Página de Facebook**, todos los **martes y jueves a las 09:17 AM (hora CDMX)**.

- **Orden de publicación:** siempre se toma la foto **más reciente** subida a `01-Por-publicar/`.
- **Caption automático:** **Gemini (`gemini-4-hydrogen`)** analiza la imagen, verifica privacidad médica y redacta el caption en el tono de la Dra. con invitación a agendar consulta (WTC CDMX / Consulta Virtual, datos en la bio).
- **Sin repeticiones:** tras publicar, la foto se mueve a `02-Publicadas/` en Drive y queda registrada en `fotos-profesionales/historial.json`.

---

## Paso 1. Crear las carpetas en Google Drive

1. En el Google Drive de la Dra., crea una carpeta principal llamada **`Instagram Dra Cynthia`** (o el nombre que prefieran).
2. Dentro de esa carpeta, crea **3 subcarpetas**:
   - `01-Por-publicar` *(donde la Dra. sube sus fotos)*
   - `02-Publicadas` *(donde el robot mueve las fotos ya publicadas)*
   - `03-Revisar` *(opcional: si la IA detecta sangre explícita, rostro de paciente o un expediente legible, mueve la foto aquí en vez de publicarla)*
3. Abre cada subcarpeta y copia su **Folder ID** desde la URL del navegador:
   - Ejemplo: en `https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz`, el ID es **`1AbCdEfGhIjKlMnOpQrStUvWxYz`**.
   - Guarda los 3 IDs.

---

## Paso 2. Crear la Cuenta de Servicio (Service Account) en Google Cloud (gratis)

Esto permite que GitHub Actions lea y mueva archivos **únicamente** dentro de esa carpeta compartida, sin acceso al resto del Drive.

1. Entra a [Google Cloud Console](https://console.cloud.google.com/) y crea un proyecto nuevo (ej. `dra-cynthia-redes`) o usa uno existente.
2. En el menú lateral ve a **APIs y servicios → Biblioteca**, busca **Google Drive API** y haz clic en **Habilitar**.
3. Ve a **IAM y administración → Cuentas de servicio** → **Crear cuenta de servicio**:
   - Nombre: `publicador-fotos-redes`
   - Haz clic en **Crear y continuar** → **Listo** (no necesita roles de proyecto).
4. Haz clic en la cuenta de servicio recién creada:
   - Copia su correo electrónico (termina en `@...iam.gserviceaccount.com`).
   - Ve a la pestaña **Claves** → **Agregar clave** → **Crear clave nueva** → **JSON** → **Crear**.
   - Se descargará un archivo `.json` en tu computadora (**no lo subas nunca a GitHub**).
5. **Compartir la carpeta de Drive con la cuenta de servicio:**
   - Regresa a Google Drive, haz clic derecho en la carpeta principal **`Instagram Dra Cynthia`** → **Compartir**.
   - Pega el correo de la cuenta de servicio (`...@...iam.gserviceaccount.com`), asígnale permiso de **Editor** (necesario para mover fotos a `02-Publicadas`) y desmarca "Notificar a las personas".

---

## Paso 3. Obtener la API Key de Gemini (`GEMINI_API_KEY`)

1. Entra a [Google AI Studio](https://aistudio.google.com/apikey).
2. Haz clic en **Create API key** y copia la clave generada.

---

## Paso 4. Agregar los secretos en GitHub

En tu repositorio (`dracynthiareyes/dracynthiareyes.github.io`), ve a:
**Settings → Secrets and variables → Actions → New repository secret**

Los secretos de Meta (`IG_USER_ID`, `IG_ACCESS_TOKEN`, `FB_PAGE_ID`, `FB_PAGE_ACCESS_TOKEN`) **ya existen** por OncoUpdates. Solo agrega estos nuevos:

| Nombre del Secret | Valor | Obligatorio |
|---|---|---|
| `GEMINI_API_KEY` | Clave de Google AI Studio | Sí |
| `GDRIVE_SERVICE_ACCOUNT_JSON` | Contenido completo del archivo `.json` descargado en el Paso 2 | Sí |
| `GDRIVE_PENDING_FOLDER_ID` | ID de la carpeta `01-Por-publicar` | Sí |
| `GDRIVE_PUBLISHED_FOLDER_ID` | ID de la carpeta `02-Publicadas` | Sí |
| `GDRIVE_REVIEW_FOLDER_ID` | ID de la carpeta `03-Revisar` | Opcional (recomendado) |

---

## Paso 5. Configurar el disparo puntual en `cron-job.org` (Martes y Jueves)

Al igual que con OncoUpdates, conviene usar **[cron-job.org](https://cron-job.org)** para garantizar puntualidad a las **09:17 AM CDMX**:

- **Horario:** Martes y Jueves a las `09:17` (`America/Mexico_City`)
- **Método:** `POST`
- **URL:**
  ```text
  https://api.github.com/repos/dracynthiareyes/dracynthiareyes.github.io/actions/workflows/fotos-profesionales-publish.yml/dispatches
  ```
- **Headers:**
  - `Authorization: Bearer <Tu mismo Fine-grained PAT de GitHub>`
  - `Accept: application/vnd.github+json`
  - `Content-Type: application/json`
- **Body:**
  ```json
  {"ref":"main"}
  ```

---

## Paso 6. Primera prueba segura (`dry_run`)

Antes de dejarlo publicar en vivo:

1. Sube 1 foto de prueba a `01-Por-publicar` en Google Drive.
2. En GitHub, ve a **Actions → Publicar Fotos Profesionales (IG y FB) → Run workflow**.
3. Marca la casilla **`dry_run = true`** y ejecuta el workflow.
4. Abre el log del paso **"Preparar foto más reciente y generar caption con Gemini"**: ahí verás si la foto fue marcada como apta y el caption exacto que redactó Gemini, **sin publicar nada ni mover la foto**.
5. Cuando te guste el resultado, vuelve a ejecutarlo con `dry_run = false` (o espera al martes/jueves a las 09:17 AM).

---

## Consejos de uso diario para la Dra. Cynthia

- **Subir fotos:** solo arrastra o sube las fotos a `01-Por-publicar` desde la app de Google Drive en su celular. Soporta fotos directas de iPhone (`.heic`), `.jpg` y `.png`.
- **Prioridad:** si sube una foto hoy de un congreso o consulta, **esa será la primera en salir** el siguiente martes o jueves.
- **Dar contexto (opcional):** si quiere que el caption mencione el nombre de un evento o lugar específico, puede tocar los tres puntos del archivo en Google Drive → **Detalles y actividad** → **Agregar descripción** (ej. *"Ponencia en el Congreso Nacional de Ginecología Oncológica en Guadalajara"*) o ponerlo en el nombre del archivo.
- **Si la carpeta está vacía:** el martes o jueves no se publica nada y no genera ningún error.
