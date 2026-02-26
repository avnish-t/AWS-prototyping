import json
import os

from src.shared.dynamo import get_item, put_item
from src.shared.s3 import put_json
from src.shared.ids import new_id
from src.shared.translate import translate_text
from src.shared.bedrock import claude_json
from src.shared.retrieval import retrieve
from src.shared.schemas import TEACHCONTENT_SCHEMA, QUIZPLAN_SCHEMA
from src.shared.validate import must_validate

DOC_TABLE = os.environ["DOC_TABLE"]
CHUNK_TABLE = os.environ["CHUNK_TABLE"]
MISSION_TABLE = os.environ["MISSION_TABLE"]
MISSIONS_BUCKET = os.environ["MISSIONS_BUCKET"]

def _prompt(name: str) -> str:
    here = os.path.dirname(__file__)
    path = os.path.normpath(os.path.join(here, "..", "shared", "prompts", name))
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

PROMPT_TEACH = _prompt("teachcontent.txt")
PROMPT_QUIZ = _prompt("quizplan.txt")

def _resp(code: int, body: dict):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body, ensure_ascii=False)}

def lambda_handler(event, context):
    try:
        payload = json.loads(event.get("body") or "{}") if "body" in event else event
        document_id = payload["document_id"]
        ui_language = (payload.get("ui_language") or "en").strip()
        mission_index = int(payload.get("mission_index", 0))

        doc = get_item(DOC_TABLE, {"document_id": document_id})
        if not doc or doc.get("status") != "ready":
            return _resp(404, {"error": "DOC_NOT_READY"})

        plan = doc.get("session_plan") or {}
        subs = plan.get("subtopics") or []
        if not subs:
            return _resp(400, {"error": "NO_SUBTOPICS"})

        mission_index = max(0, min(mission_index, len(subs)-1))
        sub = subs[mission_index]
        title = sub.get("title") or f"Mission {mission_index+1}"
        objectives = sub.get("learning_objectives") or []
        chunk_refs = set(sub.get("chunk_refs") or [])

        query_text = f"{title}\nObjectives: {', '.join(objectives)}"
        hits = retrieve(document_id, CHUNK_TABLE, query_text, topk=10)

        if chunk_refs:
            hits = [h for h in hits if h.get("chunk_id") in chunk_refs]

        if not hits:
            return _resp(404, {"error": "NO_RETRIEVAL"})

        # Build context; translate chunks to ui_language if needed
        context_blocks = []
        for h in hits:
            txt = h.get("content", "")
            lang = h.get("language_code", "en")
            if ui_language and ui_language != lang:
                txt = translate_text(txt, lang, ui_language)
            context_blocks.append(f"[{h.get('chunk_id')}] {txt}")

        context = "\n\n".join(context_blocks)[:24000]

        teach = claude_json(PROMPT_TEACH.format(ui_language=ui_language, context=context), max_tokens=1400)
        quiz = claude_json(PROMPT_QUIZ.format(ui_language=ui_language, context=context), max_tokens=1400)

        teach.setdefault("content_id", new_id())
        teach.setdefault("schema_version", "1.0.0")
        teach.setdefault("language_code", ui_language)

        quiz.setdefault("quiz_id", new_id())
        quiz.setdefault("schema_version", "1.0.0")
        quiz.setdefault("passing_score", 60)

        must_validate(teach, TEACHCONTENT_SCHEMA)
        must_validate(quiz, QUIZPLAN_SCHEMA)

        mission_id = new_id()
        mission_key = f"missions/{document_id}/{mission_id}/mission.json"

        pkg = {
            "mission_id": mission_id,
            "document_id": document_id,
            "mission_index": mission_index,
            "subtopic": sub,
            "teach_content": teach,
            "quiz_plan": quiz
        }

        put_json(MISSIONS_BUCKET, mission_key, pkg)

        put_item(MISSION_TABLE, {
            "mission_id": mission_id,
            "document_id": document_id,
            "mission_index": mission_index,
            "ui_language": ui_language,
            "mission_s3_key": mission_key
        })

        return _resp(200, {"mission_id": mission_id, "mission_s3_key": mission_key})

    except Exception as e:
        return _resp(500, {"error": str(e)[:300]})