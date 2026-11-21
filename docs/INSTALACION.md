# Instalación, despliegue y configuración

Guía completa para correr la app en local, con Docker o en la nube, y para
configurar el login y el bot de WhatsApp. El resumen del proyecto está en el
[README](../README.md) y el diseño interno en [ARQUITECTURA.md](ARQUITECTURA.md).

Todas las variables de entorno están listadas en [`.env.example`](../.env.example).

## Correr en local (desarrollo)

Backend:
```bash
cd backend
pip install -r requirements.txt
set ADMIN_USERNAME=admin
set ADMIN_PASSWORD=admin123
set COOKIE_SECURE=false
uvicorn main:app --reload --port 8000
```

**Para que funcione el OCR de PDFs escaneados en local (Windows):** instala
Tesseract (`winget install UB-Mannheim.TesseractOCR`) y descarga el modelo de
español a `backend/tessdata/spa.traineddata` desde
[tesseract-ocr/tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast).
No hace falta configurar ninguna variable de entorno — `extractor.py` detecta
automáticamente el binario en su ruta de instalación estándar de Windows
(`C:\Program Files\Tesseract-OCR\tesseract.exe`) y el modelo de español en
`backend/tessdata/` si no los encuentra primero en el PATH. Si instalaste
Tesseract en otra ruta, puedes forzarla con `set TESSERACT_CMD=<ruta-al-exe>`,
o `set TESSDATA_PREFIX=<ruta-a-tessdata>` para el modelo de idioma.

En Docker esto no aplica — el `Dockerfile` ya instala Tesseract con el
paquete de español incluido en el PATH del sistema.

Frontend (en otra terminal):
```bash
cd frontend
npm install
npm run dev
```

Abre `http://localhost:5173` — el frontend llama al backend en `:8000` automáticamente.

## Correr con Docker (recomendado para probar como en producción)

```bash
docker compose up --build
```

Abre `http://localhost:8000`. Los datos quedan en un volumen Docker
(`manifiestos-data`), así que sobreviven a reinicios del contenedor.

## Login

La app requiere iniciar sesión — nadie puede ver ni modificar manifiestos sin
loguearse primero. El primer usuario (admin) se crea automáticamente al
arrancar el backend, a partir de estas variables de entorno:

```bash
ADMIN_USERNAME=admin
ADMIN_PASSWORD=una-clave-segura
```

**Importante:** defínelas *antes* del primer arranque en producción — si el
backend arranca sin ningún usuario y sin estas variables, nadie podrá entrar
hasta que crees un usuario manualmente (ver abajo).

Para agregar más usuarios (por ejemplo, el contador) o resetear una
contraseña, corre desde `backend/`:
```bash
python create_user.py <usuario> <password>
```

**Desarrollo local (`http://localhost`, sin HTTPS):** el navegador rechaza
cookies `Secure` sobre HTTP plano, así que para probar login en tu máquina
define:
```bash
set COOKIE_SECURE=false
```
antes de levantar el backend con `uvicorn`. En cualquier despliegue real
(Fly/Render/Railway, todos con HTTPS automático) deja esta variable sin
definir — por defecto es `true`.

No hay recuperación de contraseña por correo ni roles distintos entre
usuarios (todo usuario logueado puede hacer lo mismo) — para el tamaño de
este equipo (1-3 personas), `create_user.py` cubre resetear accesos.

## Desplegar en la nube

La app es un solo contenedor Docker + un volumen para la base de datos SQLite.
Cualquiera de estas opciones funciona (elige una y crea tu propia cuenta —
esto no lo puedo hacer yo por ti).

**En todas las opciones, define `ADMIN_USERNAME` y `ADMIN_PASSWORD`** en las
variables de entorno del servicio — sin ellas, el primer arranque no crea
ningún usuario y nadie podrá entrar a la app.

### Opción A — Fly.io (recomendado, tiene volúmenes persistentes gratis)
```bash
# 1. Instala flyctl y autentícate: https://fly.io/docs/hands-on/install-flyctl/
fly auth login
# 2. Desde la carpeta del proyecto (ya incluye fly.toml):
fly launch --no-deploy   # usa la config existente, no la sobreescribas
fly volumes create manifiestos_data --size 1 --region bog
fly deploy
```

### Opción B — Railway
1. Crea un proyecto nuevo desde este repo (Railway detecta el Dockerfile solo).
2. Agrega un Volume montado en `/app/data`.
3. Define la variable de entorno `MANIFIESTOS_DB_PATH=/app/data/manifiestos.db`.
4. Deploy.

### Opción C — Render
1. "New Web Service" desde este repo, tipo Docker.
2. Agrega un **Persistent Disk** montado en `/app/data` (el plan Free de Render
   no incluye disco persistente — sin esto, los datos se borran en cada
   redeploy).
3. Variable de entorno `MANIFIESTOS_DB_PATH=/app/data/manifiestos.db`.

Una vez desplegada, cualquier celular con navegador puede entrar a la URL
pública y usar "Agregar a pantalla de inicio" para instalarla como app.

## Instalar como app en el celular (PWA)

Abre la URL en Chrome (Android) o Safari (iPhone) → menú → "Agregar a la
pantalla de inicio". Queda con ícono propio, sin pasar por ninguna tienda de
apps.

## Bot de WhatsApp

Puedes enviar el PDF de un manifiesto directamente a un número de WhatsApp
Business y la app lo procesa igual que si lo hubieras subido desde el
navegador (extrae, revisa duplicados, guarda, y responde con un resumen).

**Esto requiere configuración manual que no puede hacer un asistente
automatizado** — crear la cuenta, verificar el número y generar credenciales
son pasos que solo tú puedes completar como dueño de la cuenta de WhatsApp
Business:

1. Crea una cuenta en [Meta for Developers](https://developers.facebook.com/)
   y una app de tipo "Business".
2. Dentro de la app, agrega el producto **WhatsApp** y sigue el asistente para
   verificar un número de WhatsApp Business (puede ser un número nuevo, no
   tiene que ser tu celular personal).
3. En la sección WhatsApp → API Setup, copia el **Access Token** temporal (o
   genera uno permanente en System Users) y el **Phone Number ID**.
4. Define un texto cualquiera como tu **Verify Token** (tú lo inventas, ej.
   `manifiestos-verify-2026`).
5. Configura las siguientes variables de entorno donde despliegues el backend:
   ```bash
   WHATSAPP_ACCESS_TOKEN=...       # Access Token del paso 3
   WHATSAPP_PHONE_NUMBER_ID=...    # Phone Number ID del paso 3
   WHATSAPP_VERIFY_TOKEN=...       # el texto que inventaste en el paso 4
   WHATSAPP_ADMIN_NUMBER=57300...  # tu número, con indicativo, sin '+', para recibir alertas de SOAT
   ```
6. En Meta, en la sección Webhooks, configura la URL
   `https://TU-DOMINIO/api/whatsapp/webhook` con el mismo Verify Token del
   paso 4, y suscríbete al campo `messages`. **La app tiene que estar ya
   desplegada en una URL pública (no `localhost`) para este paso** — Meta
   necesita poder alcanzarla.
7. Envía un PDF de manifiesto al número de WhatsApp Business verificado y
   deberías recibir la confirmación en segundos.

Si un manifiesto llega por WhatsApp con un número que ya existe, la app NO lo
guarda automáticamente — responde explicando el conflicto y pide resolverlo
desde la app web, para evitar duplicados accidentales.

