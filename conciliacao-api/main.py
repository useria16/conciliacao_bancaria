import uuid
import tempfile
import os
# v2
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from conciliacao import processar_conciliacao  # noqa: E402

app = FastAPI(title="Conciliação Bancária Daxx")

# Origens permitidas: localhost (dev) + IP da VPS em produção
_ip = os.getenv("CORS_ORIGIN", "")
_port = os.getenv("CORS_PORT", "3000")
ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3002",
    "http://frontend:3000",
    *([f"http://{_ip}:{_port}"] if _ip else []),
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

SESSIONS: dict[str, dict] = {}
TMP_BASE = Path(tempfile.gettempdir()) / "daxx-conciliacao"
TMP_BASE.mkdir(exist_ok=True)


@app.post("/conciliar")
async def conciliar(
    banco: UploadFile = File(...),
    interno: UploadFile = File(...),
):
    banco_nome    = banco.filename    or "banco.xlsx"
    interno_nome  = interno.filename  or "interno.xlsx"

    if not banco_nome.endswith(".xlsx") or not interno_nome.endswith(".xlsx"):
        raise HTTPException(400, "Apenas arquivos .xlsx são aceitos.")

    session_id    = str(uuid.uuid4())
    session_dir   = TMP_BASE / session_id
    session_dir.mkdir()

    banco_path    = session_dir / banco_nome
    interno_path  = session_dir / interno_nome

    banco_path.write_bytes(await banco.read())
    interno_path.write_bytes(await interno.read())

    try:
        resultado = processar_conciliacao(banco_path, interno_path, session_dir)
    except Exception as e:
        raise HTTPException(500, f"Erro ao processar conciliação: {e}")

    SESSIONS[session_id] = resultado
    return {
        "session_id":          session_id,
        "resumo":              resultado["resumo"],
        "conciliado_filename": resultado["conciliado_filename"],
        "auditoria_filename":  resultado["auditoria_filename"],
    }


@app.get("/download/{session_id}/conciliado")
def download_conciliado(session_id: str):
    session = _get_session(session_id)
    return FileResponse(
        Path(session["conciliado_path"]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=session["conciliado_filename"],
    )


@app.get("/download/{session_id}/auditoria")
def download_auditoria(session_id: str):
    session = _get_session(session_id)
    return FileResponse(
        Path(session["auditoria_path"]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=session["auditoria_filename"],
    )


@app.get("/health")
def health():
    return {"status": "ok"}


def _get_session(session_id: str) -> dict:
    session = SESSIONS.get(session_id)
    if not session:
        raise HTTPException(404, "Sessão não encontrada. Reprocesse os arquivos.")
    return session
