import boto3

_comp = None

def comprehend():
    global _comp
    if _comp is None:
        _comp = boto3.client("comprehend")
    return _comp

def detect_language(text: str) -> str:
    sample = (text or "").strip()
    if len(sample.encode("utf-8")) < 20:
        return "en"
    r = comprehend().detect_dominant_language(Text=sample[:4500])
    langs = r.get("Languages", [])
    if not langs:
        return "en"
    langs.sort(key=lambda x: x.get("Score", 0.0), reverse=True)
    return langs[0].get("LanguageCode", "en") or "en"