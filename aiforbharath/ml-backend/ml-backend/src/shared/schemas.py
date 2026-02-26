TEACHCONTENT_SCHEMA = {
  "type": "object",
  "required": ["content_id", "schema_version", "language_code", "sections"],
  "properties": {
    "content_id": {"type": "string"},
    "schema_version": {"type": "string"},
    "language_code": {"type": "string"},
    "sections": {
      "type": "array",
      "minItems": 2,
      "items": {
        "type": "object",
        "required": ["section_id", "title", "content"],
        "properties": {
          "section_id": {"type": "string"},
          "title": {"type": "string"},
          "content": {"type": "string"},
          "media_references": {
            "type": "array",
            "items": {
              "type": "object",
              "required": ["url", "caption"],
              "properties": {"url": {"type": "string"}, "caption": {"type": "string"}}
            }
          }
        }
      }
    }
  }
}

QUIZPLAN_SCHEMA = {
  "type": "object",
  "required": ["quiz_id", "schema_version", "questions", "passing_score"],
  "properties": {
    "quiz_id": {"type": "string"},
    "schema_version": {"type": "string"},
    "passing_score": {"type": "number"},
    "questions": {
      "type": "array",
      "minItems": 3,
      "maxItems": 5,
      "items": {
        "type": "object",
        "required": ["question_id", "type", "prompt", "max_score"],
        "properties": {
          "question_id": {"type": "string"},
          "type": {"type": "string", "enum": ["mcq", "truefalse", "openended"]},
          "prompt": {"type": "string"},
          "options": {"type": "array", "items": {"type": "string"}},
          "correct_answer": {},
          "rubric": {"type": "string"},
          "max_score": {"type": "number"}
        }
      }
    }
  }
}