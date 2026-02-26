import json
import boto3
from typing import Any
from .config import BEDROCK_REGION, BEDROCK_TITAN_EMBED_MODEL_ID, BEDROCK_CLAUDE_MODEL_ID

_br = None

def bedrock_runtime():
    global _br
    if _br is None:
        _br = boto3.client("bedrock-runtime", region_name=BEDROCK_REGION)
    return _br

def titan_embed(text: str) -> list[float]:
    body = {"inputText": (text or "")[:8000]}
    r = bedrock_runtime().invoke_model(
        modelId=BEDROCK_TITAN_EMBED_MODEL_ID,
        body=json.dumps(body).encode("utf-8")
    )
    out = json.loads(r["body"].read().decode("utf-8"))
    return out["embedding"]

def claude_text(prompt: str, system: str | None = None, max_tokens: int = 1200) -> str:
    sys = system or "You are a careful assistant. Follow instructions exactly."
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "system": sys,
        "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}]}],
        "temperature": 0.2
    }
    r = bedrock_runtime().invoke_model(
        modelId=BEDROCK_CLAUDE_MODEL_ID,  # Inference profile ARN
        body=json.dumps(body).encode("utf-8")
    )
    out = json.loads(r["body"].read().decode("utf-8"))
    return out["content"][0]["text"]

def claude_json(prompt: str, system: str | None = None, max_tokens: int = 1200) -> Any:
    txt = claude_text(prompt, system=system or "Output ONLY valid JSON.", max_tokens=max_tokens)
    return json.loads(txt)