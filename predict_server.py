"""Free, local word + phrase prediction for the Blink Communicator (uses Ollama, no API key).
Setup:  1) install Ollama from https://ollama.com   2) ollama pull qwen2.5:3b
        3) pip install fastapi uvicorn             4) uvicorn predict_server:app --port 8001
Optional: PROVIDER=claude (needs `pip install anthropic` and ANTHROPIC_API_KEY) switches back to the paid Claude API.
"""
import json, os, re, threading, traceback, urllib.request
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROVIDER = os.getenv("PROVIDER", "ollama")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")      # fits easily in 6 GB VRAM; try gemma2:2b or qwen2.5:7b
CLAUDE_MODEL = os.getenv("MODEL", "claude-haiku-5-5")

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
                   allow_methods=["POST", "GET"], allow_headers=["*"])

SYSTEM = """You power the prediction row of an eye-blink keyboard for a person who cannot speak or type.
Each selection costs them seconds, so predictions must be short and practical (comfort, pain, food, drink, people, requests for help).
Input JSON: text (typed so far, may end mid-word), lang ("en" or "hi"), recent (their recent spoken sentences).
Reply with ONLY JSON: {"words": [...], "sentences": [...]}
- words: 4 single words. If text ends mid-word, complete words that start with that partial word. Otherwise the likeliest next words. If text is empty, likely sentence starters.
- sentences: 3 different COMPLETE sentences (max 8 words) that begin with exactly the text given, then continue it differently each time. If text is empty, 3 likely short sentences.
- Match the vocabulary of the recent sentences. If lang is "hi", write Devanagari Hindi.
Examples:
{"text":"My back h","lang":"en","recent":[]} -> {"words":["hurts","hurt","has","hurting"],"sentences":["My back hurts a lot","My back hurts when I sit","My back has been sore"]}
{"text":"Can you call ","lang":"en","recent":[]} -> {"words":["the","my","someone","him"],"sentences":["Can you call the nurse","Can you call my daughter","Can you call the doctor"]}
{"text":"","lang":"en","recent":["I am thirsty"]} -> {"words":["I","please","can","thank"],"sentences":["I am thirsty","Please help me","Can you come here"]}"""

class Req(BaseModel):
    text: str = ""
    lang: str = "en"
    recent: list[str] = []

def ask_ollama(user: str) -> str:
    body = json.dumps({"model": OLLAMA_MODEL, "stream": False, "format": "json", "keep_alive": "30m",
                       "options": {"temperature": 0.3, "num_predict": 160},
                       "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(OLLAMA_URL + "/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["message"]["content"]

def ask_claude(user: str) -> str:
    import anthropic
    msg = anthropic.Anthropic().messages.create(model=CLAUDE_MODEL, max_tokens=200, system=SYSTEM,
                                                messages=[{"role": "user", "content": user}])
    return "".join(b.text for b in msg.content if b.type == "text")

def continuation(text: str, sentence: str):
    """Turn a complete sentence into the part to append after `text` (None if it does not start with text)."""
    sentence = sentence.strip()
    for base in (text, text.rstrip()):
        if sentence.lower().startswith(base.lower()):
            cont = sentence[len(base):]
            return cont.lstrip() if text.endswith(" ") else cont
    return None

def run(req: Req) -> dict:
    user = json.dumps(req.model_dump(), ensure_ascii=False)
    raw = ask_claude(user) if PROVIDER == "claude" else ask_ollama(user)
    m = re.search(r"\{.*\}", raw, re.S)
    data = json.loads(m.group(0)) if m else {}
    text = req.text
    words = [w.strip() for w in data.get("words", []) if isinstance(w, str) and w.strip()]
    part = re.search(r"(\S+)$", text)                       # text ends mid-word -> keep only completions of it
    if part:
        p = part.group(1).lower()
        words = [w for w in words if w.lower().startswith(p) and w.lower() != p]
    phrases = []
    for sen in data.get("sentences", data.get("phrases", [])):
        if isinstance(sen, str):
            c = continuation(text, sen)
            if c and c.strip() and len(c.split()) <= 10 and c not in phrases:
                phrases.append(c)
    if not text.strip():                       # nothing typed yet: offer the person's own most recent sentences
        phrases = list(dict.fromkeys(x.strip() for x in reversed(req.recent) if x.strip()))[:3]
    return {"words": list(dict.fromkeys(words))[:4], "phrases": phrases[:3]}

@app.on_event("startup")
def warm_up():                      # load the model into memory so the first real request is fast
    def go():
        try: run(Req(text=""))
        except Exception: pass
    threading.Thread(target=go, daemon=True).start()

@app.get("/")
def ok():
    return {"ok": True, "provider": PROVIDER, "model": CLAUDE_MODEL if PROVIDER == "claude" else OLLAMA_MODEL}

@app.post("/predict")
def predict(req: Req):
    try:
        return run(req)
    except Exception as e:
        traceback.print_exc()                      # shows the real reason in the server terminal
        raise HTTPException(status_code=502, detail=str(e))
