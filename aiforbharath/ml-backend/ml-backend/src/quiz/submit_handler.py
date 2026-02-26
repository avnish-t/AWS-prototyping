import json
import os

from src.shared.dynamo import put_item, get_item
from src.shared.s3 import get_json
from src.shared.bedrock import claude_json
from src.shared.ids import new_id
from src.shared.session import now_iso

QUIZ_TABLE = os.environ["QUIZ_TABLE"]
MISSION_TABLE = os.environ["MISSION_TABLE"]
MISSIONS_BUCKET = os.environ["MISSIONS_BUCKET"]

def _prompt(name: str) -> str:
    here = os.path.dirname(__file__)
    path = os.path.normpath(os.path.join(here, "..", "shared", "prompts", name))
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

PROMPT_GRADE = _prompt("grade_openended.txt")

def _resp(code: int, body: dict):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body, ensure_ascii=False)}

def lambda_handler(event, context):
    try:
        payload = json.loads(event.get("body") or "{}") if "body" in event else event
        session_id = payload["session_id"]
        mission_id = payload["mission_id"]
        question_id = payload["question_id"]
        answer = payload.get("answer", "")

        mission_row = get_item(MISSION_TABLE, {"mission_id": mission_id})
        if not mission_row:
            return _resp(404, {"error": "MISSION_NOT_FOUND"})

        mission = get_json(MISSIONS_BUCKET, mission_row["mission_s3_key"])
        questions = mission["quiz_plan"].get("questions") or []
        q = next((x for x in questions if x.get("question_id") == question_id), None)
        if not q:
            return _resp(404, {"error": "QUESTION_NOT_FOUND"})

        qtype = q["type"]
        max_score = float(q.get("max_score", 1.0))

        score = 0.0
        feedback = ""
        correct_answer = None

        if qtype in ("mcq", "truefalse"):
            correct_answer = q.get("correct_answer")
            if str(answer).strip().lower() == str(correct_answer).strip().lower():
                score = max_score
                feedback = "Correct."
            else:
                score = 0.0
                feedback = "Incorrect."
        else:
            graded = claude_json(PROMPT_GRADE.format(
                prompt=q.get("prompt", ""),
                rubric=q.get("rubric", ""),
                answer=answer,
                max_score=max_score
            ), max_tokens=400)
            score = float(graded.get("score", 0.0))
            feedback = graded.get("feedback", "")
            correct_answer = graded.get("correct_answer")

        attempt_id = new_id()
        put_item(QUIZ_TABLE, {
            "session_id": session_id,
            "attempt_id": attempt_id,
            "mission_id": mission_id,
            "question_id": question_id,
            "timestamp": now_iso(),
            "answer": answer,
            "score": score,
            "max_score": max_score,
            "feedback": feedback
        })

        return _resp(200, {"score": score, "max_score": max_score, "feedback": feedback, "correct_answer": correct_answer})

    except Exception as e:
        return _resp(500, {"error": str(e)[:300]})