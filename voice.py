#!/usr/bin/env python3
"""free-voice: Gemini TTS on the free tier. Standard library only.

Commands (run `python voice.py <cmd> -h` for options):
  say      Text -> WAV. Whole script in ONE request (split only past ~1500 words).
  design   Create an own voice from a description (free, not counted). Saves to voices.json.
  delete   Delete an own voice (by name or voice_... id).
  voices   List studio / catalog voices (GET /v1beta/voices).
  mine     List own voices from voices.json.
  default  Set the default voice in config.json.
  usage    Show today's request counts per model.
  trim     Cut a WAV to N seconds.
  page     Build voices.html (picker) from a JSON list of {name, desc, wav}.
The API key is read from key.txt next to this file and is never printed.
"""
import argparse, base64, datetime, io, json, os, re, sys, time, urllib.error, urllib.request, wave

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(HERE, "key.txt")
USAGE_FILE = os.path.join(HERE, "usage.json")
CONFIG_FILE = os.path.join(HERE, "config.json")
VOICES_FILE = os.path.join(HERE, "voices.json")
BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts",
          "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]
DAILY_LIMIT = 10
MAX_WORDS = 1500


# ---------- small helpers ----------
def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def api_key():
    try:
        with open(KEY_FILE, encoding="utf-8-sig") as f:
            k = f.read().strip()
    except OSError:
        k = ""
    if not k:
        sys.exit("No API key: put it in " + KEY_FILE)
    return k


def pacific_day():
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=8)).strftime("%Y-%m-%d")


class ApiError(Exception):
    def __init__(self, status, body):
        super().__init__(f"HTTP {status}: {body[:800]}")
        self.status, self.body = status, body


def call(method, path, body=None, query=None):
    url = BASE + path
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"x-goog-api-key": api_key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            raw = r.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode("utf-8", "replace")) from None


import urllib.parse  # noqa: E402  (after call() for readability)


# ---------- usage ----------
def usage_today():
    u = load_json(USAGE_FILE, {})
    day = pacific_day()
    if u.get("day") != day:
        u = {"day": day, "counts": {}}
    return u


def bump(model, full=False):
    u = usage_today()
    c = u["counts"]
    c[model] = DAILY_LIMIT if full else c.get(model, 0) + 1
    save_json(USAGE_FILE, u)


def retry_seconds(body):
    """Seconds to wait from a 429 body ('Please retry in 18h30m5s' or retryDelay '42s')."""
    m = re.search(r'"retryDelay"\s*:\s*"([\d.]+)s"', body)
    if m:
        return float(m.group(1))
    m = re.search(r"retry in\s+((?:[\d.]+\s*[hms]\w*\s*)+)", body, re.I)
    if m:
        total = 0.0
        for n, unit in re.findall(r"([\d.]+)\s*([hms])", m.group(1)):
            total += float(n) * {"h": 3600, "m": 60, "s": 1}[unit]
        return total
    return None


# ---------- audio ----------
def pcm_to_wav(pcm, rate=24000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return buf.getvalue()


def wav_frames(wav_bytes):
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        return w.getparams(), w.readframes(w.getnframes())


def join_wavs(parts):
    if len(parts) == 1:
        return parts[0]
    params, _ = wav_frames(parts[0])
    gap = b"\x00\x00" * int(params.framerate * 0.4)
    pcm = gap.join(wav_frames(p)[1] for p in parts)
    return pcm_to_wav(pcm, params.framerate)


def trim_wav(wav_bytes, seconds):
    params, pcm = wav_frames(wav_bytes)
    n = int(params.framerate * seconds) * params.sampwidth * params.nchannels
    pcm = pcm[:n]
    fade = int(params.framerate * 0.3) * params.sampwidth  # 0.3 s fade-out (mono 16-bit)
    if params.sampwidth == 2 and params.nchannels == 1 and len(pcm) > fade:
        import array
        a = array.array("h", pcm[-fade:])
        L = len(a)
        for i in range(L):
            a[i] = int(a[i] * (L - i) / L)
        pcm = pcm[:-fade] + a.tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams(params); w.writeframes(pcm)
    return buf.getvalue()


def find_audio(obj):
    """Return (data_b64, mime) of the last audio object anywhere in the response."""
    found = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("type") == "audio" and o.get("data"):
                found.append((o["data"], o.get("mime_type", "audio/wav")))
            elif "inlineData" in o and isinstance(o["inlineData"], dict):
                found.append((o["inlineData"].get("data"), o["inlineData"].get("mimeType", "audio/l16")))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obj)
    return found[-1] if found else (None, None)


def to_wav(data_b64, mime):
    raw = base64.b64decode(data_b64)
    if raw[:4] == b"RIFF":
        return raw
    m = re.search(r"rate=(\d+)", mime or "")
    return pcm_to_wav(raw, int(m.group(1)) if m else 24000)


# ---------- TTS ----------
def tts_request(model, text, voice, style):
    content = {"type": "text", "text": text}
    if style:
        content["annotations"] = [{"type": "speech_metadata", "style": style}]
    body = {"model": model,
            "input": [{"type": "user_input", "content": [content]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    try:
        resp = call("POST", "/interactions", body)
    except ApiError as e:
        # Older preview models may only speak generateContent.
        if e.status in (400, 404) and "2.5" in model and not voice.startswith("voice"):
            prompt = f"Say in a {style} way: {text}" if style else text
            gbody = {"contents": [{"parts": [{"text": prompt}]}],
                     "generationConfig": {"responseModalities": ["AUDIO"],
                                          "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            resp = call("POST", f"/models/{model}:generateContent", gbody)
        else:
            raise
    data, mime = find_audio(resp)
    if not data:
        raise ApiError(0, "No audio in response: " + json.dumps(resp)[:500])
    return to_wav(data, mime)


def synth(text, voice, style, model=None):
    """One request, rotating through models on quota. Returns (wav_bytes, model_used)."""
    order = [model] if model else MODELS
    last = None
    for m in order:
        if not model and usage_today()["counts"].get(m, 0) >= DAILY_LIMIT:
            continue
        for attempt in range(3):
            try:
                wav = tts_request(m, text, voice, style)
                bump(m)
                return wav, m
            except ApiError as e:
                last = e
                if e.status == 429:
                    wait = retry_seconds(e.body)
                    if wait is not None and wait < 60 and attempt < 2:
                        print(f"[{m}] rate limit, waiting {wait:.0f}s", file=sys.stderr)
                        time.sleep(wait + 1)
                        continue
                    bump(m, full=True)
                    print(f"[{m}] quota used up, trying next model", file=sys.stderr)
                elif e.status in (500, 503) and attempt < 2:
                    time.sleep(5)
                    continue
                elif e.status in (400, 404) and not model:
                    print(f"[{m}] not usable ({e.status}), trying next model", file=sys.stderr)
                else:
                    raise
                break
    raise SystemExit(f"All models failed or are out of quota today. Last error: {last}")


def split_text(text, limit=MAX_WORDS):
    if len(text.split()) <= limit:
        return [text]
    chunks, cur = [], []
    paras = re.split(r"(\n\s*\n)", text)
    units = []
    for p in paras:
        if len(p.split()) > limit:
            units += re.split(r"(?<=[.!?])\s+", p)
        else:
            units.append(p)
    for u in units:
        if cur and len(" ".join(cur + [u]).split()) > limit:
            chunks.append(" ".join(cur).strip()); cur = []
        cur.append(u)
    if cur and " ".join(cur).strip():
        chunks.append(" ".join(cur).strip())
    return chunks


def resolve_voice(v):
    if not v:
        v = load_json(CONFIG_FILE, {}).get("default_voice", "Kore")
    own = load_json(VOICES_FILE, {})
    if v in own:
        return own[v]["id"]
    return v


# ---------- commands ----------
def cmd_say(a):
    text = open(a.file, encoding="utf-8").read() if a.file else a.text
    if not text:
        sys.exit("Give text or --file")
    voice = resolve_voice(a.voice)
    style = a.style if a.style is not None else load_json(CONFIG_FILE, {}).get("default_style")
    parts, used = [], []
    for chunk in split_text(text):
        wav, m = synth(chunk, voice, style, a.model)
        parts.append(wav); used.append(m)
    out = a.out or os.path.join(os.getcwd(), "voice.wav")
    with open(out, "wb") as f:
        f.write(join_wavs(parts))
    print(f"Saved {out}")
    print(f"Model used: {', '.join(dict.fromkeys(used))} ({len(parts)} request{'s' if len(parts) > 1 else ''})")


def cmd_design(a):
    body = {"store": True, "voice": {"model": a.model, "type": "prompted", "display_name": a.name,
                                     "gender": a.gender, "language_code": a.lang,
                                     "prompted": {"input": a.desc}}}
    resp = call("POST", "/voices", body)
    vid = resp.get("id") or resp.get("name", "").split("/")[-1]
    own = load_json(VOICES_FILE, {})
    own[a.name] = {"id": vid, "description": a.desc, "gender": a.gender, "language_code": a.lang}
    save_json(VOICES_FILE, own)
    data = (resp.get("sample_audio") or {}).get("data")
    if data and a.preview:
        wav = to_wav(data, (resp.get("sample_audio") or {}).get("mime_type"))
        if a.seconds:
            wav = trim_wav(wav, a.seconds)
        with open(a.preview, "wb") as f:
            f.write(wav)
        print(f"Preview: {a.preview}")
    print(f"Created voice {a.name} = {vid}")


def cmd_delete(a):
    own = load_json(VOICES_FILE, {})
    name = next((n for n, v in own.items() if n == a.voice or v["id"] == a.voice), None)
    vid = own[name]["id"] if name else a.voice
    call("DELETE", f"/voices/{vid}")
    if name:
        del own[name]; save_json(VOICES_FILE, own)
    print(f"Deleted {name or vid}")


def cmd_voices(a):
    q = {"type": a.type, "gender": a.gender, "search": a.search, "language_code": a.lang, "page_size": a.n}
    resp = call("GET", "/voices", query=q)
    for v in resp.get("voices", []):
        print(f"{v.get('id')}\t{v.get('display_name', '')}\t{v.get('gender', '')}\t{v.get('language_code', '')}\t{v.get('description', '')}")


def cmd_mine(a):
    cfg = load_json(CONFIG_FILE, {})
    for n, v in load_json(VOICES_FILE, {}).items():
        star = " (default)" if cfg.get("default_voice") == n else ""
        print(f"{n}{star}\t{v['id']}\t{v.get('description', '')}")
    print("default:", cfg.get("default_voice", "Kore"))


def cmd_default(a):
    cfg = load_json(CONFIG_FILE, {})
    cfg["default_voice"] = a.voice
    if a.style is not None:
        cfg["default_style"] = a.style
    save_json(CONFIG_FILE, cfg)
    print(f"Default voice: {a.voice}")


def cmd_usage(a):
    u = usage_today()
    print(f"Pacific day {u['day']}  (limit {DAILY_LIMIT}/model/day)")
    for m in MODELS:
        print(f"  {m}: {u['counts'].get(m, 0)}/{DAILY_LIMIT}")


def cmd_trim(a):
    with open(a.input, "rb") as f:
        wav = trim_wav(f.read(), a.seconds)
    with open(a.out or a.input, "wb") as f:
        f.write(wav)
    print("Trimmed")


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Pick a voice</title>
<style>body{font:16px system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 16px;background:#f7f7f5;color:#222}
h1{font-size:24px}.v{background:#fff;border:1px solid #ddd;border-radius:10px;padding:16px 18px;margin:14px 0}
.v h2{margin:0 0 4px;font-size:18px}.v .k{font-size:12px;color:#888;text-transform:uppercase;letter-spacing:.05em}
.v p{margin:6px 0 10px;color:#555}audio{width:100%}button{margin-top:10px;padding:8px 18px;border:0;border-radius:6px;background:#222;color:#fff;cursor:pointer;font-size:15px}
button.ok{background:#2a7a3a}</style></head><body><h1>Pick a voice</h1><p>Listen, then press <b>Pick</b> and paste the name into the chat.</p>
__ITEMS__
<script>function pick(b,n){navigator.clipboard.writeText(n).then(()=>{document.querySelectorAll('button').forEach(x=>{x.className='';x.textContent='Pick'});b.className='ok';b.textContent='Copied: '+n})}</script></body></html>"""


def cmd_page(a):
    import html
    items = load_json(a.list, [])
    out = []
    base_dir = os.path.dirname(os.path.abspath(a.list))
    for it in items:
        wav = it["wav"] if os.path.isabs(it["wav"]) else os.path.join(base_dir, it["wav"])  # relative = next to the list
        with open(wav, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        n = html.escape(it["name"])
        out.append(f'<div class="v"><div class="k">{html.escape(it.get("kind", ""))}</div><h2>{n}</h2>'
                   f'<p>{html.escape(it.get("desc", ""))}</p><audio controls src="data:audio/wav;base64,{b64}"></audio>'
                   f'<br><button onclick="pick(this,{json.dumps(it["name"])})">Pick</button></div>')
    path = a.out or os.path.join(HERE, "voices.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(PAGE.replace("__ITEMS__", "\n".join(out)))
    print(f"Saved {path}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("say"); x.add_argument("text", nargs="?"); x.add_argument("-f", "--file")
    x.add_argument("-v", "--voice"); x.add_argument("-s", "--style"); x.add_argument("-o", "--out")
    x.add_argument("-m", "--model", help="force one model (no rotation)"); x.set_defaults(fn=cmd_say)
    x = s.add_parser("design"); x.add_argument("--name", required=True); x.add_argument("--desc", required=True)
    x.add_argument("--gender", default="male"); x.add_argument("--lang", default="en-US")
    x.add_argument("--model", default=MODELS[0]); x.add_argument("--preview"); x.add_argument("--seconds", type=float, default=12)
    x.set_defaults(fn=cmd_design)
    x = s.add_parser("delete"); x.add_argument("voice"); x.set_defaults(fn=cmd_delete)
    x = s.add_parser("voices"); x.add_argument("--type"); x.add_argument("--gender"); x.add_argument("--search")
    x.add_argument("--lang"); x.add_argument("-n", type=int, default=50); x.set_defaults(fn=cmd_voices)
    x = s.add_parser("mine"); x.set_defaults(fn=cmd_mine)
    x = s.add_parser("default"); x.add_argument("voice"); x.add_argument("--style"); x.set_defaults(fn=cmd_default)
    x = s.add_parser("usage"); x.set_defaults(fn=cmd_usage)
    x = s.add_parser("trim"); x.add_argument("input"); x.add_argument("--seconds", type=float, default=12)
    x.add_argument("-o", "--out"); x.set_defaults(fn=cmd_trim)
    x = s.add_parser("page"); x.add_argument("list"); x.add_argument("-o", "--out"); x.set_defaults(fn=cmd_page)
    a = p.parse_args()
    try:
        a.fn(a)
    except ApiError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
