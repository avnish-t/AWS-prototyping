import base64
import json
import os
import re

import boto3
from src.shared.ids import new_id
from src.shared.s3 import put_bytes
from src.shared.dynamo import put_item
from src.shared.session import now_iso, new_session

UPLOADS_BUCKET = os.environ["UPLOADS_BUCKET"]
DOC_TABLE = os.environ["DOC_TABLE"]
SESSION_TABLE = os.environ["SESSION_TABLE"]
INGEST_FUNCTION_NAME = os.environ.get("INGEST_FUNCTION_NAME", "")

_lambda = None
def lambda_client():
    global _lambda
    if _lambda is None:
        _lambda = boto3.client("lambda")
    return _lambda

def _resp(code: int, body: dict):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body, ensure_ascii=False)}

def _parse_multipart(event):
    ctype = (event.get("headers") or {}).get("content-type") or (event.get("headers") or {}).get("Content-Type") or ""
    m = re.search(r"boundary=([^;]+)", ctype)
    if not m:
        raise ValueError("Missing multipart boundary")
    boundary = m.group(1)

    raw = base64.b64decode(event["body"]) if event.get("isBase64Encoded") else event["body"].encode("utf-8")
    parts = raw.split(b"--" + boundary.encode())

    for p in parts:
        if b'Content-Disposition' in p and b'name="file"' in p:
            head, _, tail = p.partition(b"\r\n\r\n")
            file_bytes = tail.rsplit(b"\r\n", 1)[0]
            filename = "upload.pdf"
            fm = re.search(br'filename="([^"]+)"', head)
            if fm:
                filename = fm.group(1).decode(errors="ignore")
            return file_bytes, filename

    raise ValueError("file field not found")

def lambda_handler(event, context):
    try:
        headers = event.get("headers") or {}
        ctype = (headers.get("content-type") or headers.get("Content-Type") or "").lower()

        ui_language = "en"
        filename = "upload.pdf"
        pdf_bytes = b""

        if "multipart/form-data" in ctype:
            pdf_bytes, filename = _parse_multipart(event)
            qs = event.get("queryStringParameters") or {}
            ui_language = (qs.get("ui_language") or "en").strip()
        else:
            body = event.get("body") or "{}"
            if event.get("isBase64Encoded"):
                body = base64.b64decode(body).decode("utf-8", errors="ignore")
            payload = json.loads(body)
            ui_language = (payload.get("ui_language") or "en").strip()
            filename = payload.get("filename") or "upload.pdf"
            pdf_b64 = payload.get("pdf_base64")
            if not pdf_b64:
                return _resp(400, {"error": "Provide multipart file or pdf_base64"})
            pdf_bytes = base64.b64decode(pdf_b64)

        if len(pdf_bytes) < 100 * 1024 or len(pdf_bytes) > 50 * 1024 * 1024:
            return _resp(400, {"error": "File size must be 100KB to 50MB"})

        user_id = "anonymous"
        document_id = new_id()
        s3_key = f"documents/{user_id}/{document_id}.pdf"

        put_bytes(UPLOADS_BUCKET, s3_key, pdf_bytes, "application/pdf")

        put_item(DOC_TABLE, {
            "document_id": document_id,
            "user_id": user_id,
            "filename": filename,
            "s3_key": s3_key,
            "status": "processing",
            "created_at": now_iso()
        })

        sess = new_session(document_id, ui_language)
        put_item(SESSION_TABLE, sess)

        if INGEST_FUNCTION_NAME:
            lambda_client().invoke(
                FunctionName=INGEST_FUNCTION_NAME,
                InvocationType="Event",
                Payload=json.dumps({"document_id": document_id, "s3_key": s3_key}).encode("utf-8"),
            )

        return _resp(200, {"document_id": document_id, "status": "processing", "session_id": sess["session_id"]})

    except Exception as e:
        return _resp(500, {"error": str(e)[:300]})