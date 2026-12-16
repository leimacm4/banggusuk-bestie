"""설정 화면: 내 컴퓨터의 브라우저에서만 열리는 작은 웹페이지. bot.py 가 켜질 때 같이 켜져요."""
import base64, binascii, http.server, json, os, re, secrets as rnd, threading, time, tomllib, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__)); KEY = rnd.token_urlsafe(24); PORT = 0; LOCK = threading.RLock()
B = None   # bot.py 모듈 (켜질 때 넣어 줌)
class Bad(Exception): pass          # 사용자에게 그대로 보여 줄 안내

# ---------- 파일 쓰기 ----------
def q(v):
    """TOML 값으로 바꿈 (글자·숫자·참거짓·숫자 목록)."""
    if isinstance(v, (bool, int, float, list)): return json.dumps(v)
    return json.dumps(re.sub(r"[\x00-\x09\x0b-\x1f\x7f\ud800-\udfff]", " ", str(v)), ensure_ascii=False)
def write(p, text, check=True, mode=0o600):
    """다 쓴 다음 바꿔치기 → 쓰다가 꺼져도 파일이 안 깨짐."""
    if check: tomllib.loads(text)
    fd = os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f: f.write(text)
    os.replace(p + ".tmp", p); B._cache.pop(p, None)
def put(text, section, key, val):
    """설명 주석은 그대로 두고 [section] 안의 값 하나만 바꿈. 없으면 새로 넣음."""
    m = re.search(rf"(?ms)^\[{re.escape(section)}\][^\n]*\n(.*?)(?=^\[|\Z)", text)
    if not m: return text.rstrip() + f"\n\n[{section}]\n{key} = {q(val)}\n"
    body, n = re.subn(rf"""(?m)^({key}\s*=\s*)("(?:\\.|[^"\\])*"|\[[^\]]*\]|[^\s#]+)""", lambda x: x[1] + q(val), m[1], count=1)
    return text[:m.start(1)] + (body if n else f"{key} = {q(val)}\n" + m[1]) + text[m.end(1):]
def put_config(changes):
    with LOCK:
        p = B.path("config.toml"); text = open(p, encoding="utf-8-sig").read()
        for (s, k), v in changes.items(): text = put(text, s, k, v)
        write(p, text)
def put_secret(k, v):
    with LOCK:
        d = B.secrets(); d.pop(k, None)
        if v: d[k] = v
        write(B.path("config.env"), "# 비밀 파일: 남에게 보내거나 올리지 마세요\n" + "".join(f"{a}={b}\n" for a, b in d.items()), check=False)

# ---------- 입력 확인 ----------
def text(v, n, name=""):
    v = str(v or "").strip()
    if len(v) > n: raise Bad(f"{name or '글'}이 너무 길어요. {n}자까지 쓸 수 있어요.")
    return v
def num(v, lo, hi, name):
    try: v = float(v)
    except (TypeError, ValueError): raise Bad(f"{name}은(는) 숫자로 적어 주세요.") from None
    if not lo <= v <= hi: raise Bad(f"{name}은(는) {lo}~{hi} 사이로 적어 주세요.")
    return int(v) if v == int(v) else v
def char_id(v, must=True):
    v = str(v or "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", v) or (must and v not in B.characters()): raise Bad("그 캐릭터를 찾지 못했어요. 화면을 새로 고쳐 주세요.")
    return v
def char_form(d):
    c = {"name": text(d.get("name"), 20, "이름"), "age": num(d.get("age") or 20, 19, 150, "나이")}
    if not c["name"]: raise Bad("캐릭터 이름을 적어 주세요.")
    for k, n, label in (("job", 100, "하는 일"), ("calls_user", 20, "호칭"), ("personality", 1000, "성격"), ("speech", 500, "말투"), ("likes", 300, "좋아하는 것")): c[k] = text(d.get(k), n, label)
    c["reply_chance"] = num(d.get("reply_chance", .7), 0, 1, "대답할 확률")
    c["examples"] = [{"user": text(e.get("user"), 300, "말투 예시"), "reply": text(e.get("reply"), 500, "말투 예시")} for e in (d.get("examples") or [])[:30] if str(e.get("user") or "").strip() and str(e.get("reply") or "").strip()]
    return c

# ---------- 화면에서 부르는 기능 ----------
def api_state(d):
    sec = B.secrets(); cfg = B.config(); chars = B.characters()
    me = B.owner()
    with B.LOCK: notes = [{"id": int(k), "who": B.name_of(int(k)), "note": n} for k, v in B.STATE["notes"].items() for n in v]; people = [{"id": i, "name": B.STATE["people"].get(str(i), ""), "mine": i == me} for i in cfg.get("user", {}).get("allowed_ids", [])]; pend = [{"id": k, **v} for k, v in B.PENDING.items() if k not in cfg.get("user", {}).get("allowed_ids", [])]
    return {"version": B.VERSION(), "user": cfg.get("user", {}), "llm": {k: v for k, v in cfg.get("llm", {}).items() if k != "extra"}, "chat": cfg.get("chat", {}),
            "has_key": bool(sec.get("LLM_API_KEY")), "notes": notes, "people": people, "paused": B.STATE["paused"], "pending": pend,
            "chars": [{"id": k, **c, "has_token": bool(sec.get(f"TOKEN_{k.upper()}")), "on": k in B.BOTS, "bot": B.BOTS[k].user if k in B.BOTS else "", "group_ok": k in B.BOTS and B.BOTS[k].group_ok, "error": B.ERRORS.get(k, "")} for k, c in chars.items()]}
def api_user(d):
    put_config({("user", "name"): text(d.get("name"), 20, "이름") or "친구", ("user", "about"): text(d.get("about"), 500, "내 소개")})
def api_allow(d):
    i = int(num(d.get("id"), 1, 10**15, "텔레그램 번호")); ids = [x for x in B.opt("user", "allowed_ids", []) if x != i]
    first = not B.owner() and d.get("on", True)
    put_config({("user", "owner_id"): B.owner() or i, ("user", "allowed_ids"): ids + ([i] if d.get("on", True) else [])})
    if first: B.adopt(i)
    with B.LOCK:
        p = B.PENDING.pop(i, None)
        if p and d.get("on", True): B.STATE["people"][str(i)] = p["name"]
    B.save_state()
def api_owner(d):
    i = int(num(d.get("id"), 1, 10**15, "텔레그램 번호"))
    if i not in B.opt("user", "allowed_ids", []): raise Bad("먼저 허락한 사람이어야 해요.")
    put_config({("user", "owner_id"): i})
NET = ("https://api.openai.com/v1", "https://generativelanguage.googleapis.com/v1beta/openai", "https://openrouter.ai/api/v1", "https://api.groq.com/openai/v1")   # 열쇠가 꼭 필요한 인터넷 서버
def url_of(d):
    u = text(d.get("base_url"), 300, "주소").rstrip("/")
    if not re.match(r"https?://[^\s/]+", u): raise Bad("AI 서버 주소는 http:// 로 시작해야 해요.")
    return u
def api_models(d):
    u = url_of(d); net = any(u == x for x in NET); key = text(d.get("key"), 300) or (B.secrets().get("LLM_API_KEY") if u == B.opt("llm", "base_url", "").rstrip("/") else "") or ""   # 저장된 열쇠를 다른 주소로 보내지 않음
    if net and not key: raise Bad("API 키를 먼저 넣어 주세요.")
    if not key.isascii(): raise Bad("API 키에 쓸 수 없는 글자가 있어요. 다시 복사해 주세요.")
    try:
        with urllib.request.urlopen(urllib.request.Request(u + "/models", headers=B.ai_head(key)), timeout=15 if net else 6) as r: names = [m["id"] for m in json.load(r).get("data") or [] if not re.search(r"embed|bge-|rerank|whisper|tts|dall-e|image|audio|realtime|transcribe|moderation|sora|veo|imagen|davinci|babbage", m["id"], re.I)]   # 대화용이 아닌 모델은 뺌
    except urllib.error.HTTPError as e: raise Bad(B.ai_error(e.code, e.read(3000).decode("utf-8", "replace")) or f"AI 서버가 거절했어요 (오류 {e.code}).") from None
    except Exception: raise Bad("인터넷 AI 서버에 연결하지 못했어요. 인터넷을 확인해 주세요." if net else "AI 서버에 연결하지 못했어요. 프로그램이 켜져 있는지, 주소가 맞는지 확인해 주세요.") from None
    if not names: raise Bad("연결은 됐는데 받아 둔 모델이 없어요. 먼저 모델을 내려받아 주세요.")
    return {"models": names}
def api_llm(d):
    u = url_of(d); key = text(d.get("key"), 300); moved = u != B.opt("llm", "base_url", "").rstrip("/")   # 서버를 바꾸면 예전 열쇠는 지움
    if u in NET and not key and (moved or not B.secrets().get("LLM_API_KEY")): raise Bad("API 키를 먼저 넣어 주세요.")
    if re.search(r"[^\x21-\x7e]", key): raise Bad("API 키에 쓸 수 없는 글자가 있어요. 다시 복사해 주세요.")
    cfg = {("llm", "base_url"): u, ("llm", "model"): text(d.get("model"), 200, "모델 이름"), ("llm", "temperature"): num(d.get("temperature", .7), 0, 2, "자유로움"), ("llm", "max_tokens"): int(num(d.get("max_tokens", 1500), 100, 32000, "답 길이 한도"))}   # 다 확인한 뒤에 저장
    if moved and not key: put_secret("LLM_API_KEY", "")
    put_config(cfg)
    if key or d.get("clear_key"): put_secret("LLM_API_KEY", key)
def api_chat(d):
    put_config({("chat", "history"): int(num(d.get("history", 30), 2, 200, "기억할 말 개수")), ("chat", "remember"): bool(d.get("remember"))})
def api_char(d):
    c = char_form(d)
    with LOCK:
        cid = char_id(d["id"]) if d.get("id") else "c" + rnd.token_hex(4); p = B.path("characters", cid + ".toml")
        if any(k != cid and o["name"] == c["name"] for k, o in B.characters().items()): raise Bad("같은 이름의 캐릭터가 이미 있어요.")
        s = "# 설정 화면에서 저장한 캐릭터 파일\n" + "".join(f"{k} = {q(v)}\n" for k, v in c.items() if k != "examples")
        write(p, s + "".join(f"\n[[examples]]\nuser = {q(e['user'])}\nreply = {q(e['reply'])}\n" for e in c["examples"]), mode=0o644)
    return {"id": cid}
def api_char_delete(d):
    cid = char_id(d.get("id"))
    if len(B.characters()) < 2: raise Bad("캐릭터는 한 명은 있어야 해요.")
    os.makedirs(B.path("deleted"), exist_ok=True)
    os.replace(B.path("characters", cid + ".toml"), B.path("deleted", f"{cid}_{time.strftime('%Y%m%d_%H%M%S')}.toml")); put_secret(f"TOKEN_{cid.upper()}", ""); B.sync_bots()
def api_token(d):
    cid = char_id(d.get("id")); t = text(d.get("token"), 200); k = f"TOKEN_{cid.upper()}"
    if t:
        if not re.fullmatch(r"\d{5,}:[A-Za-z0-9_-]{20,}", t): raise Bad("토큰 모양이 아니에요. @BotFather 가 준 긴 글자를 통째로 붙여 넣어 주세요.")
        if any(a != k and b == t for a, b in B.secrets().items()): raise Bad("다른 캐릭터가 이미 쓰는 토큰이에요. 캐릭터마다 봇을 따로 만들어 주세요.")
        try: B.Bot(cid, t).call("getMe")
        except RuntimeError as e: raise Bad("텔레그램이 이 토큰을 모른대요. 다시 복사해 주세요." if re.search("40[14]", str(e)) else "텔레그램에 연결하지 못했어요. 인터넷을 확인해 주세요.") from None
    put_secret(k, t); B.sync_bots()
def api_try(d):
    """저장하기 전에 말투를 시험. 대화 기록에는 안 남음."""
    c = char_form(d); chars = {**B.characters(), "_try": c}; said = text(d.get("say"), 500) or "안녕! 뭐 하고 있었어?"
    try: out = B.clean(B.llm(B.build("_try", {"_try": c}, {"group": False, "log": [{"who": "user", "name": "", "text": said}]})), [x["name"] for x in chars.values()])
    except RuntimeError as e: raise Bad(str(e)) from None
    except Exception: raise Bad("AI 모델이 답하지 않았어요. 'AI 모델' 칸에서 연결을 확인해 주세요.") from None
    return {"reply": out or "(빈 답이 왔어요. 다시 눌러 보세요)"}
def api_talk_log(d): return {"log": B.web_log(char_id(d.get("id")))}
def api_talk_reset(d): B.web_reset(char_id(d.get("id")))
def api_talk(d):
    """화면 대화창에서 한 말에 답함."""
    cid = char_id(d.get("id")); said = text(d.get("say"), 2000); pic = b""
    if d.get("photo"):
        try: pic = base64.b64decode(str(d["photo"]).removeprefix("data:image/jpeg;base64,"), validate=True)
        except (binascii.Error, ValueError): pass
        if not pic.startswith(b"\xff\xd8\xff"): raise Bad("사진을 읽지 못했어요. 다른 사진으로 해 보세요.")
    if not said and not pic: raise Bad("할 말을 적거나 사진을 골라 주세요.")
    if B.STATE["paused"]: raise Bad("쉬는 중이에요. 위의 '다시 시작'을 눌러 주세요.")
    blind = "지금 고른 AI 모델은 사진을 못 보는 것 같아요. 사진을 볼 수 있는 모델로 바꾸거나 '새로 시작'을 눌러 주세요."
    try: B.web_talk(cid, said, pic)
    except RuntimeError as e: raise Bad(blind if pic and "찾지 못했어요" in str(e) else str(e)) from None
    except urllib.error.HTTPError as e: B.log(f"화면 대화 실패: 오류 {e.code}"); raise Bad(blind if any(m["photo"] for m in B.web_log(cid)[-10:]) or pic else f"AI 서버가 거절했어요 (오류 {e.code}).") from None
    except Exception as e: B.log(f"화면 대화 실패: {type(e).__name__}"); raise Bad("AI 모델이 답하지 않았어요. 'AI 모델 연결'에서 연결을 확인해 주세요.") from None
    return api_talk_log(d)
def api_photo(d):
    n = str(d.get("name") or "")
    if not re.fullmatch(r"[0-9a-f]{16}\.jpg", n): raise Bad("사진을 찾지 못했어요.")
    return {"photo": B.photo(n)}
def api_forget(d):
    with B.LOCK:
        mem = B.STATE["notes"].get(str(d.get("id")), [])
        if d.get("all"): B.STATE["notes"] = {}
        elif d.get("note") in mem: mem.remove(d["note"])
    B.save_state()
def api_pause(d): B.STATE["paused"] = bool(d.get("on")); B.save_state()
API = {k[4:]: v for k, v in list(globals().items()) if k.startswith("api_")}

# ---------- 서버 ----------
class Page(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, body, kind="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode(); nonce = getattr(self, "nonce", "")
        self.send_response(code)
        for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                     ("Content-Security-Policy", f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; connect-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def mine(self): return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")    # 다른 사이트가 몰래 부르는 것 막기
    def do_GET(self):
        if not self.mine(): return self.out(403, {"error": "막힘"})
        if self.path == "/ping": return self.out(200, {"app": "ai-friend-bot"})
        if self.path != "/": return self.out(404, {"error": "없음"})
        self.nonce = rnd.token_urlsafe(12); html = open(os.path.join(HERE, "settings.html"), encoding="utf-8").read()
        self.out(200, html.replace("__NONCE__", self.nonce).replace("__KEY__", KEY).encode(), "text/html")
    def do_POST(self):
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if not self.mine() or not rnd.compare_digest(self.headers.get("X-Key", "").encode(), KEY.encode()): return self.out(403, {"error": "봇이 다시 켜졌어요. 화면을 새로 고쳐 주세요."})
        if not 0 <= n <= (3_000_000 if self.path == "/api/talk" else 200_000): return self.out(413, {"error": "내용이 너무 커요."})
        f = API.get(self.path.removeprefix("/api/")); raw = self.rfile.read(n)
        if not f: return self.out(404, {"error": "없는 기능이에요."})
        try:
            d = json.loads(raw or b"{}")
            if not isinstance(d, dict): raise Bad("내용을 읽지 못했어요.")
            self.out(200, f(d) or {"ok": True})
        except Bad as e: self.out(400, {"error": str(e)})
        except (Exception, SystemExit) as e: B.log(f"설정 화면 오류: {type(e).__name__}"); self.out(500, {"error": f"저장하지 못했어요 ({type(e).__name__}). 봇 창을 확인해 주세요."})

def running(port):
    """이미 켜져 있는 방구석 절친이면 True."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/ping", timeout=2) as r: return json.load(r).get("app") == "ai-friend-bot"
    except Exception: return False
def show(url):
    if not os.environ.get("NO_BROWSER"): threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
def start(bot, first=8765):
    """빈 포트를 찾아 켬. 이미 켜져 있으면 그 화면만 열고 None."""
    global B, PORT
    B = bot; first = int(os.environ.get("SETTINGS_PORT", first))
    class Server(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = os.name != "nt"
    for p in range(first, first + 10):
        if running(p): webbrowser.open(f"http://127.0.0.1:{p}/") if not os.environ.get("NO_BROWSER") else None; return None
        try: s = Server(("127.0.0.1", p), Page)
        except OSError: continue
        PORT = p; threading.Thread(target=s.serve_forever, daemon=True).start(); return f"http://127.0.0.1:{p}/"
    raise SystemExit("설정 화면을 열 자리(포트)가 없어요. 컴퓨터를 다시 켠 뒤 해 보세요.")
