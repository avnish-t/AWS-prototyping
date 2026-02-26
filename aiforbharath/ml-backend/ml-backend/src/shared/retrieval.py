import math
from .config import VECTOR_BACKEND, RETRIEVAL_TOPK
from .bedrock import titan_embed
from .dynamo import query_chunks_by_document
from .opensearch import knn_search
from .config import OS_INDEX_CHUNKS

def _cosine(a: list[float], b: list[float]) -> float:
    dot = na = nb = 0.0
    n = min(len(a), len(b))
    for i in range(n):
        dot += a[i]*b[i]
        na += a[i]*a[i]
        nb += b[i]*b[i]
    if na <= 0 or nb <= 0:
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))

def retrieve(document_id: str, chunks_table: str, query: str, topk: int = RETRIEVAL_TOPK) -> list[dict]:
    qv = titan_embed(query)

    if VECTOR_BACKEND == "opensearch":
        res = knn_search(OS_INDEX_CHUNKS, qv, k=topk, filters={"document_id": document_id})
        hits = (res.get("hits") or {}).get("hits") or []
        out = []
        for h in hits:
            src = h.get("_source") or {}
            out.append(src)
        return out

    # default: ddb_cosine
    items = query_chunks_by_document(chunks_table, document_id)
    scored = []
    for it in items:
        ev = it.get("embedding")
        if not ev:
            continue
        sim = _cosine(qv, ev)
        scored.append((sim, it))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [it for _, it in scored[:topk]]