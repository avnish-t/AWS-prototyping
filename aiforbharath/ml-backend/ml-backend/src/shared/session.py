import time
from .ids import new_id

def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def new_session(document_id: str, ui_language: str) -> dict:
    return {
        "session_id": new_id(),
        "document_id": document_id,
        "ui_language": ui_language,
        "status": "active",
        "created_at": now_iso()
    }