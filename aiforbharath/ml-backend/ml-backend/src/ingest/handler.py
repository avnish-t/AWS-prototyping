import os

from src.shared.textract import extract_text_from_s3_pdf
from src.shared.chunking import chunk_text
from src.shared.comprehend import detect_language
from src.shared.bedrock import titan_embed, claude_json
from src.shared.dynamo import put_item, update_item
from src.shared.ids import new_id

UPLOADS_BUCKET = os.environ["UPLOADS_BUCKET"]
DOC_TABLE = os.environ["DOC_TABLE"]
CHUNK_TABLE = os.environ["CHUNK_TABLE"]

def _prompt(name: str) -> str:
    here = os.path.dirname(__file__)
    path = os.path.normpath(os.path.join(here, "..", "shared", "prompts", name))
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

PROMPT_CONCEPTS = _prompt("concept_tags.txt")
PROMPT_SUBTOPICS = _prompt("subtopics.txt")

def lambda_handler(event, context):
    document_id = event["document_id"]
    s3_key = event["s3_key"]

    try:
        text = extract_text_from_s3_pdf(UPLOADS_BUCKET, s3_key, region_name=os.getenv("AWS_REGION"))
        if not text.strip():
            update_item(DOC_TABLE, {"document_id": document_id},
                        "SET #s=:s, error_message=:e",
                        {":s": "failed", ":e": "No text extracted"},
                        {"#s": "status"})
            return {"ok": False, "reason": "no_text"}

        doc_lang = detect_language(text[:5000])

        chunks = chunk_text(text, 200, 500)
        chunk_ids = []

        for idx, ch in enumerate(chunks):
            chunk_id = new_id()
            chunk_ids.append(chunk_id)

            ch_lang = detect_language(ch[:2000])

            concepts = claude_json(PROMPT_CONCEPTS.format(chunk=ch), max_tokens=300)
            concept_tags = concepts.get("concept_tags") or []

            emb = titan_embed(ch)

            put_item(CHUNK_TABLE, {
                "document_id": document_id,
                "chunk_id": chunk_id,
                "content": ch,
                "language_code": ch_lang,
                "concept_tags": concept_tags,
                "embedding": emb,
                "order": idx
            })

        # Subtopics (4-5)
        summary = "\n\n".join(c[:1200] for c in chunks[:12])
        subtopic_out = claude_json(PROMPT_SUBTOPICS.format(content=summary), max_tokens=1200)
        subtopics = (subtopic_out.get("subtopics") or [])[:5]

        if len(subtopics) < 4:
            # fallback to 4
            subtopics = []
            step = max(1, len(chunk_ids)//4)
            for i in range(4):
                refs = chunk_ids[i*step:(i+1)*step] or chunk_ids[:step]
                subtopics.append({
                    "subtopic_id": new_id(),
                    "title": f"Subtopic {i+1}",
                    "learning_objectives": ["Understand key ideas", "Recall important terms"],
                    "chunk_refs": refs
                })

        update_item(DOC_TABLE, {"document_id": document_id},
                    "SET #s=:s, document_language=:l, session_plan=:p",
                    {":s": "ready", ":l": doc_lang, ":p": {"subtopics": subtopics}},
                    {"#s": "status"})

        return {"ok": True, "chunks": len(chunk_ids), "subtopics": len(subtopics)}

    except Exception as e:
        update_item(DOC_TABLE, {"document_id": document_id},
                    "SET #s=:s, error_message=:e",
                    {":s": "failed", ":e": str(e)[:800]},
                    {"#s": "status"})
        return {"ok": False, "error": str(e)[:300]}