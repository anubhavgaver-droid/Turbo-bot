import httpx
from config import GROQ_API_KEY, MODEL

async def transcribe(data: bytes, name: str, lang: str | None) -> str:
    form = {"model": MODEL, "response_format": "verbose_json", "temperature": "0"}
    if lang:
        form["language"] = lang
    async with httpx.AsyncClient(timeout=600) as client:
        r = await client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            data=form, files={"file": (name, data)})
    if r.status_code == 429:
        raise RuntimeError("फ्री लिमिट पूरी हो गई, थोड़ी देर बाद भेजें।")
    if r.is_error:
        raise RuntimeError(f"Groq error {r.status_code}: {r.text[:200]}")
    body = r.json()
    lines = [s["text"].strip() for s in body.get("segments", [])]
    return "\n".join(lines) or body.get("text", "")
