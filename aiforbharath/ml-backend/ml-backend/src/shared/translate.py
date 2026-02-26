from .config import TRANSLATION_PROVIDER
from .bedrock import claude_text

def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    if not text or source_lang == target_lang:
        return text

    if TRANSLATION_PROVIDER == "claude":
        prompt = (
            f"Translate the following text from {source_lang} to {target_lang}.\n"
            f"Output ONLY the translated text (no quotes, no explanation).\n\n"
            f"{text}"
        )
        return claude_text(prompt, max_tokens=1400).strip()

    return text