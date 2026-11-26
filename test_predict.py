"""Checks Ollama + the prediction server, and times a few typical inputs.
Run (with the server already started):  python test_predict.py
"""
import json, time, urllib.request

SERVER, OLLAMA = "http://127.0.0.1:8001", "http://127.0.0.1:11434"

def get(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return json.loads(r.read())

def post(text, lang="en", recent=()):
    body = json.dumps({"text": text, "lang": lang, "recent": list(recent)}).encode()
    req = urllib.request.Request(SERVER + "/predict", body, {"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    return data, int((time.time() - t0) * 1000)

print("1) Ollama ...", end=" ")
try:
    names = [m["name"] for m in get(OLLAMA + "/api/tags")["models"]]
    print("running. Models:", ", ".join(names) or "(none pulled yet: run  ollama pull qwen2.5:3b)")
except Exception as e:
    print("NOT reachable. Install/start Ollama from ollama.com.", e); raise SystemExit(1)

print("2) Prediction server ...", end=" ")
try:
    print("running ->", get(SERVER + "/"))
except Exception as e:
    print("NOT reachable. Start it:  uvicorn predict_server:app --port 8001", e); raise SystemExit(1)

cases = [("", "en"), ("I need w", "en"), ("Please bring me ", "en"), ("My back h", "en"),
         ("Can you call ", "en"), ("मुझे प", "hi")]
times = []
print("\n3) Sample predictions (the first call can be slow while the model loads)\n")
for text, lang in cases:
    try:
        data, ms = post(text, lang, recent=["I am thirsty", "Please turn the fan on"])
        times.append(ms)
        print(f'  [{lang}] "{text}"   ({ms} ms)')
        print("      words  :", data["words"])
        print("      phrases:", data["phrases"], "\n")
    except Exception as e:
        detail = e.read().decode("utf-8", "replace") if hasattr(e, "read") else ""
        print(f'  [{lang}] "{text}"  FAILED: {e} {detail}\n')
if times:
    print(f"Average {sum(times)//len(times)} ms, slowest {max(times)} ms.")
