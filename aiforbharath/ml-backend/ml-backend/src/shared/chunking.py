import re

def _words(s: str) -> list[str]:
    return re.findall(r"\S+", s or "")

def chunk_text(text: str, min_words: int = 200, max_words: int = 500) -> list[str]:
    parts = re.split(r"\n\s*\n+", (text or "").strip())
    chunks, buf = [], []

    def flush():
        nonlocal buf
        if buf:
            chunks.append(" ".join(buf).strip())
            buf = []

    for part in parts:
        part = part.strip()
        if not part:
            continue
        ws = _words(part)
        if len(ws) > max_words:
            flush()
            for i in range(0, len(ws), max_words):
                seg = " ".join(ws[i:i+max_words]).strip()
                if seg:
                    chunks.append(seg)
            continue

        buf_ws = _words(" ".join(buf)) if buf else []
        if len(buf_ws) + len(ws) <= max_words:
            buf.append(part)
        else:
            flush()
            buf.append(part)

        if len(_words(" ".join(buf))) >= min_words:
            flush()

    flush()

    if len(chunks) >= 2 and len(_words(chunks[-1])) < min_words:
        chunks[-2] = (chunks[-2] + "\n" + chunks[-1]).strip()
        chunks.pop()

    return chunks