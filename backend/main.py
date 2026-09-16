import os

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, UploadFile, File, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from io import BytesIO
from pydantic import BaseModel

import auth
import db
import whatsapp
from excel_export import build_excel
from manifiesto_service import DuplicadoError, is_supported_filename, procesar_documento

app = FastAPI(title="Manifiestos API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

db.init_db()
auth.bootstrap_admin()

require_user = Depends(auth.get_current_user)


class ManifiestoIn(BaseModel):
    archivo_original: str | None = None
    manifiesto_no: str | None = None
    nit_empresa: str | None = None
    empresa: str | None = None
    autorizacion: str | None = None
    fecha_expedicion: str | None = None
    origen: str | None = None
    destino: str | None = None
    valor_total: float | None = None
    valor_anticipo: float | None = None
    valor_neto: float | None = None
    saldo_a_pagar: float | None = None
    placa: str | None = None
    conductor: str | None = None
    titular: str | None = None
    soat_compania: str | None = None
    soat_poliza: str | None = None
    soat_vencimiento: str | None = None


class LoginIn(BaseModel):
    username: str
    password: str


@app.post("/api/auth/login")
async def login_route(data: LoginIn, response: Response):
    user = auth.login(data.username, data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    auth.set_session_cookie(response, user["id"])
    return {"username": user["username"]}


@app.post("/api/auth/logout")
async def logout_route(request: Request, response: Response):
    auth.clear_session_cookie(request, response)
    return {"ok": True}


@app.get("/api/auth/me")
async def me_route(user: dict = require_user):
    return {"username": user["username"]}


def _duplicado_detail(exc: DuplicadoError) -> dict:
    existing = exc.existing
    return {
        "message": "Ya existe un manifiesto con este número",
        "existing_id": existing["id"],
        "fecha_expedicion": existing["fecha_expedicion"],
        "empresa": existing["empresa"],
        "nuevos_campos": exc.nuevos_campos,
    }


@app.post("/api/manifiestos/upload")
async def upload_manifiesto(file: UploadFile = File(...), force: bool = Query(False), user: dict = require_user):
    if not is_supported_filename(file.filename):
        raise HTTPException(status_code=400, detail="El archivo debe ser un PDF o una foto (JPG, PNG, WEBP)")

    file_bytes = await file.read()

    try:
        return procesar_documento(file_bytes, file.filename, force=force)
    except DuplicadoError as exc:
        raise HTTPException(status_code=409, detail=_duplicado_detail(exc))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"No se pudo leer el documento: {exc}")


@app.get("/api/manifiestos")
async def get_manifiestos(
    desde: str | None = None,
    hasta: str | None = None,
    placa: str | None = None,
    conductor: str | None = None,
    user: dict = require_user,
):
    return db.list_manifiestos(desde=desde, hasta=hasta, placa=placa, conductor=conductor)


@app.get("/api/manifiestos/report")
async def get_report(
    desde: str | None = None,
    hasta: str | None = None,
    placa: str | None = None,
    conductor: str | None = None,
    user: dict = require_user,
):
    return db.report_by_conductor_y_placa(desde=desde, hasta=hasta, placa=placa, conductor=conductor)


@app.get("/api/manifiestos/alertas/soat")
async def get_soat_alertas(dias: int = 30, user: dict = require_user):
    return db.soat_expirando(dias=dias)


@app.put("/api/manifiestos/{manifiesto_id}")
async def edit_manifiesto(manifiesto_id: int, data: ManifiestoIn, user: dict = require_user):
    existing = db.get_manifiesto(manifiesto_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Manifiesto no encontrado")
    payload = {**existing, **data.dict(exclude_unset=True)}
    db.update_manifiesto(manifiesto_id, payload)
    return db.get_manifiesto(manifiesto_id)


@app.delete("/api/manifiestos/{manifiesto_id}")
async def remove_manifiesto(manifiesto_id: int, user: dict = require_user):
    existing = db.get_manifiesto(manifiesto_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Manifiesto no encontrado")
    db.delete_manifiesto(manifiesto_id)
    return {"ok": True}


@app.get("/api/manifiestos/export/excel")
async def export_excel(
    desde: str | None = None,
    hasta: str | None = None,
    placa: str | None = None,
    conductor: str | None = None,
    user: dict = require_user,
):
    records = db.list_manifiestos(desde=desde, hasta=hasta, placa=placa, conductor=conductor)
    xlsx_bytes = build_excel(records)
    return StreamingResponse(
        BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=manifiestos.xlsx"},
    )


def _reply_seguro(to: str, text: str) -> None:
    """Envía una respuesta de WhatsApp sin dejar que un fallo del envío tumbe el webhook."""
    try:
        whatsapp.send_whatsapp_message(to, text)
    except Exception:
        pass


def _resumen_manifiesto(m: dict) -> str:
    return (
        f"Manifiesto {m.get('manifiesto_no') or 's/n'} guardado.\n"
        f"Fecha: {m.get('fecha_expedicion') or '-'}\n"
        f"{m.get('origen') or '-'} -> {m.get('destino') or '-'}\n"
        f"Valor total: ${(m.get('valor_total') or 0):,.0f}\n"
        f"Anticipo: ${(m.get('valor_anticipo') or 0):,.0f}"
    )


@app.get("/api/whatsapp/webhook")
async def whatsapp_verify(request: Request):
    params = request.query_params
    token = whatsapp.verify_token()
    if token and params.get("hub.mode") == "subscribe" and params.get("hub.verify_token") == token:
        return PlainTextResponse(params.get("hub.challenge", ""))
    raise HTTPException(status_code=403, detail="Verify token inválido")


@app.post("/api/whatsapp/webhook")
async def whatsapp_incoming(payload: dict):
    for doc in whatsapp.parse_incoming_documents(payload):
        if not is_supported_filename(doc["filename"]):
            _reply_seguro(
                doc["from"],
                "Solo puedo procesar manifiestos en PDF o foto. Envía el PDF o una foto del manifiesto y lo proceso automático.",
            )
            continue

        try:
            file_bytes = whatsapp.download_whatsapp_media(doc["media_id"])
        except Exception as exc:
            _reply_seguro(doc["from"], f"No pude descargar el archivo, intenta enviarlo de nuevo. ({exc})")
            continue

        try:
            manifiesto = procesar_documento(file_bytes, doc["filename"])
        except DuplicadoError as exc:
            existing = exc.existing
            _reply_seguro(
                doc["from"],
                f"Ya existe un manifiesto con este número, del {existing['fecha_expedicion']} "
                f"({existing['empresa']}). Si quieres guardarlo de todas formas, hazlo desde la app web.",
            )
            continue
        except Exception as exc:
            _reply_seguro(doc["from"], f"No pude leer ese documento, revisa que sea un manifiesto válido. ({exc})")
            continue

        _reply_seguro(doc["from"], _resumen_manifiesto(manifiesto))

    return {"ok": True}


def _revisar_alertas_soat():
    if not (whatsapp.is_configured() and whatsapp.admin_number()):
        return
    alertas = db.soat_expirando(dias=30)
    if not alertas:
        return
    lineas = [
        f"- {a['placa']}: vence {a['soat_vencimiento']} ({a['dias_restantes']} días)"
        for a in alertas
    ]
    texto = "Alerta SOAT — vehículos por vencer:\n" + "\n".join(lineas)
    _reply_seguro(whatsapp.admin_number(), texto)


scheduler = BackgroundScheduler()


@app.on_event("startup")
def _start_scheduler():
    scheduler.add_job(_revisar_alertas_soat, "interval", days=1, id="soat_alertas", replace_existing=True)
    scheduler.start()


@app.on_event("shutdown")
def _stop_scheduler():
    scheduler.shutdown(wait=False)


STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
