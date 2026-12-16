"""가짜 텔레그램·가짜 AI 서버로 처음부터 끝까지 시험 (인터넷·토큰 필요 없음). TEST_LLM=주소 를 주면 그 AI 로 시험."""
import base64, http.server, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ME = 777
JW, HJ, MN = ("1234567:" + "x" * 30 + t for t in ("jw", "hj", "mn")); box = {"jw": [], "hj": [], "mn": []}; box |= {JW: 1, HJ: 1, MN: 1}; sent = []; prompts = []; down = [False]; cut = [False]; blind = [False]; lost = [False]; asked = []; strict = [0]; keys = []; uid = [100]; count = [3]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, d, code=200):
        b = json.dumps(d).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if "/file/bot" in self.path:
            if lost[0]: return self.out({}, 404)
            b = b"\xff\xd8\xff" + b"1" * 5000; self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); return self.wfile.write(b)
        self.out({"data": [{"id": "fake-model"}]})
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "chat/completions" in self.path:
            prompts.append(b)
            keys.append(self.headers.get("Authorization"))
            if down[0]: return self.out({}, 500)
            if strict[0] == 1 and set(b) & {"chat_template_kwargs", "max_tokens", "temperature"}: return self.out({"error": {"message": "Unsupported parameter"}}, 400)
            if strict[0] > 1: return self.out({"error": {"message": "no"}}, strict[0])
            sysm = b["messages"][0]["content"]
            t = ("- 춘천에 산다\n- 카드 1234 5678 1234 5678" if "춘천" in b["messages"][1]["content"].split("사용자가 한 말:")[1] else "없음") if "오래 기억할 사실" in sysm else "비밀 생각</think>나래: 안녕!\n도담: 나도!" if "'나래'라는" in sysm else "반가워요."
            if blind[0] and "image_url" in json.dumps(b): return self.out({"error": {"message": "image input not supported"}}, 400)
            if cut[0]: return self.out({"choices": [{"finish_reason": "length", "message": {"content": "The user is saying"}}]})
            return self.out({"choices": [{"finish_reason": "stop", "message": {"content": t}}]})
        tok = self.path.split("/")[1][3:]; tok = tok if tok in box else "";
        if not tok: return self.out({}, 401)
        tok = tok[-2:]; meth = self.path.split("/")[2].split("?")[0]
        if meth == "getMe": return self.out({"ok": True, "result": {"username": tok[-2:] + "_bot"}})
        if meth == "getUpdates":
            q = [u for u in box[tok] if u["update_id"] >= b["offset"]]
            if not q: time.sleep(.1)
            return self.out({"ok": True, "result": q})
        if meth == "getFile": asked.append(b["file_id"]); return self.out({"ok": True, "result": {"file_path": "photos/1.jpg"}})
        if meth == "getChatMemberCount": return self.out({"ok": True, "result": count[0]})
        if meth == "sendMessage": sent.append((tok, b["chat_id"], b["text"]))
        self.out({"ok": True, "result": True})
def push(text, who=("jw",), chat=None, user=ME, age=0, **extra):
    for t in who:
        uid[0] += 1; box[t].append({"update_id": uid[0], "message": {"message_id": uid[0], "date": int(time.time()) - age, "text": text, "from": {"id": user, "first_name": f"사람{user}"}, "chat": chat or {"id": user, "type": "private"}, **extra}})
def wait(n, sec=8):
    end = time.time() + sec
    while len(sent) < n and time.time() < end: time.sleep(.05)
    time.sleep(.5); r = sent[:]; sent.clear(); return r
ok = bad = 0
def check(name, cond, got=""):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond); print("✅" if cond else "❌", name, "" if cond else repr(got)[:300])
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f"http://127.0.0.1:{srv.server_port}"
home = tempfile.mkdtemp(); k = socket.socket(); k.bind(("127.0.0.1", 0)); PORT = k.getsockname()[1]; k.close(); shutil.copytree(f"{ROOT}/characters", f"{home}/characters"); LIVE = os.environ.get("TEST_LLM"); G = {"id": -5, "type": "group"}
cfg = open(f"{ROOT}/config.example.toml", encoding="utf-8").read().replace("http://127.0.0.1:11434/v1\"\nmodel", (LIVE or U + "/v1") + "\"\nmodel").replace("remember_every = 10", "remember_every = 2").replace('model = ""', f'model = "{os.environ.get("TEST_MODEL", "")}"')
def conf(t): open(f"{home}/config.toml", "w", encoding="utf-8").write(t); time.sleep(.05)
conf(cfg); open(f"{home}/config.env", "w").write("TOKEN_NARAE=" + JW + "\nTOKEN_DODAM=" + HJ + "\n"); log = open(f"{home}/log", "w+")
def start(): return subprocess.Popen([sys.executable, f"{ROOT}/bot.py"], env={**os.environ, "BOT_HOME": home, "TELEGRAM_API": U, "PYTHONUTF8": "1", "NO_BROWSER": "1", "SETTINGS_PORT": str(PORT)}, stdout=log, stderr=log)
p = start()
try:
    push("오래된 말", age=9999); push("/start"); r = wait(1); check("처음엔 번호만 알려 줌", len(r) == 1 and "777" in r[0][2], r)
    push("안녕"); check("허락 전에는 답 안 함", wait(1, 2) == [])
    cfg = cfg.replace("allowed_ids = []", "allowed_ids = [777]"); conf(cfg)
    if LIVE:
        for t in ("안녕! 나 춘천 살아", "오늘 일이 너무 많아서 지쳤어", "근데 너 진짜 사람이야?"):
            push(t); print("나:", t); [print("  나래:", x[2]) for x in wait(1, 60)]; time.sleep(1)
        time.sleep(8); push("/memory"); print(wait(1)); push("나래야 도담아 저녁 뭐 먹을까", ("jw", "hj"), G); [print(" ", x) for x in wait(2, 60)]
    else:
        push("안녕"); r = wait(1); check("허락하면 바로 답하고, 생각·이름표·남의 말은 빠짐", r == [("jw", 777, "안녕!")], r)
        push("남이야", user=1); check("다른 사람에겐 답 안 함", wait(1, 2) == [])
        push("/start", user=5); wait(1)
        push("나 춘천 살아"); wait(1); time.sleep(.5); push("/memory"); r = wait(1); check("기억 메모, 카드번호는 안 적음", r and "춘천" in r[0][2] and "1234" not in r[0][2], r)
        push("/forget 1"); wait(1); push("/memory"); r = wait(1); check("기억 지우기", r and "없어요" in r[0][2], r)
        push("도담아 안녕", ("jw", "hj"), G); r = wait(1, 10); check("단톡: 부른 캐릭터만 한 번 답함", r == [("hj", -5, "반가워요.")], r)
        push("나래 도담 안녕", ("jw", "hj"), G); r = wait(2, 10); check("단톡: 둘 다 부르면 부른 순서로", [x[0] for x in r] == ["jw", "hj"], r)
        push("심심해", ("jw", "hj"), G); r = wait(1, 10); check("단톡: 안 불러도 한 명은 답함", 1 <= len(r) <= 2, r)
        f = f"{home}/characters/narae.toml"; t = open(f, encoding="utf-8").read(); open(f, "w", encoding="utf-8").write(t.replace("털털하고", "아주 엉뚱하고")); push("뭐해"); wait(1); check("캐릭터 고치면 다시 안 켜도 적용", "아주 엉뚱하고" in prompts[-1]["messages"][0]["content"] or "아주 엉뚱하고" in prompts[-2]["messages"][0]["content"])
        open(f, "w", encoding="utf-8").write("name = 깨짐"); push("괜찮아?"); r = wait(1); check("잘못 고쳐도 계속 돎", len(r) == 1 and "안녕" in r[0][2], r); open(f, "w", encoding="utf-8").write(t)
        push("/pause"); wait(1); push("자니"); check("쉬기", wait(1, 2) == []); push("/resume"); wait(1)
        down[0] = True; push("안녕"); r = wait(1); check("AI 서버가 죽으면 안내", r and "연결하지 못했어요" in r[0][2], r); down[0] = False
        cut[0] = True; push("안녕"); r = wait(1); check("끊긴 속생각은 안 내보냄", r and "끊겼어요" in r[0][2] and "The user" not in r[0][2], r); cut[0] = False
        # --- 설정 화면 ---
        W = f"http://127.0.0.1:{PORT}"; html = urllib.request.urlopen(W + "/").read().decode(); key = re.search(r'KEY="([^"]+)"', html)[1]
        def api(n, d={}, k=None, h={}):
            try: return 200, json.load(urllib.request.urlopen(urllib.request.Request(f"{W}/api/{n}", json.dumps(d).encode(), {"X-Key": k or key, **h})))
            except urllib.error.HTTPError as e: return e.code, json.load(e)
        check("설정 화면: 열쇠 없거나 다른 사이트면 막음", api("state", k="x")[0] == 403 and api("state", h={"Host": "evil.com"})[0] == 403)
        st = api("state"); check("설정 화면: 토큰은 절대 안 보여 줌", st[0] == 200 and "xxxxx" not in json.dumps(st[1]) and all(c["on"] for c in st[1]["chars"]), st)
        check("처음 온 사람이 허락 목록에 뜸", False if not st[1]["pending"] else st[1]["pending"][0]["id"] == 5, st[1]["pending"])
        api("allow", {"id": 5}); push("안녕", user=5); r = wait(1); check("허락하기 누르면 바로 대화됨", len(r) == 1 and r[0][1] == 5, r)
        api("allow", {"id": 5, "on": False}); push("안녕", user=5); check("빼면 바로 막힘", wait(1, 2) == [])
        new = {"name": '미나 "짱"', "age": "30", "speech": "반말\n짧게 # 하하", "reply_chance": "0.3", "examples": [{"user": "안녕", "reply": "왔어?"}, {"user": "", "reply": "x"}]}
        c, r = api("char", new); mid = r.get("id"); got = [x for x in api("state")[1]["chars"] if x["id"] == mid]; check("새 캐릭터: 따옴표·줄바꿈도 그대로 저장", got and got[0]["name"] == new["name"] and got[0]["speech"] == new["speech"] and len(got[0]["examples"]) == 1, (c, r, got))
        check("잘못된 입력은 거절", [api("char", d)[0] for d in ({"name": ""}, {**new, "age": "5"}, {**new, "id": "../x"}, new)] == [400] * 4 and api("token", {"id": mid, "token": "abc"})[0] == 400)
        check("틀린 토큰·겹친 토큰은 거절", api("token", {"id": mid, "token": "9999999:" + "q" * 35})[0] == 400 and api("token", {"id": mid, "token": JW})[0] == 400)
        check("토큰 넣으면 다시 안 켜도 바로 켜짐", api("token", {"id": mid, "token": MN})[0] == 200 and [x["on"] for x in api("state")[1]["chars"] if x["id"] == mid] == [True])
        push("안녕", ("mn",)); r = wait(1); check("새 캐릭터가 답함", r and r[0][0] == "mn", r)
        n = len(sent); c, r = api("try", {**new, "name": "시험", "say": "뭐해"}); check("저장 전에 말 걸어 보기", c == 200 and r["reply"] == "반가워요." and len(sent) == n, r)
        check("캐릭터 삭제하면 꺼짐", api("char_delete", {"id": mid})[0] == 200 and len(api("state")[1]["chars"]) == 2); push("안녕", ("mn",)); check("삭제한 캐릭터는 답 안 함", wait(1, 2) == [])
        check("모델 목록", api("models", {"base_url": U + "/v1"})[1].get("models") == ["fake-model"] and api("models", {"base_url": "http://127.0.0.1:1/v1"})[0] == 400)
        api("llm", {"base_url": U + "/v1", "model": "새모델", "temperature": .5, "max_tokens": 900}); push("안녕"); wait(1); check("모델 바꾸면 바로 적용, 다른 설정은 그대로", any(b["model"] == "새모델" and b["max_tokens"] == 900 and b.get("reasoning_effort") == "none" for b in prompts[-2:]))
        L = {"base_url": U + "/v1", "model": "유료", "temperature": .5, "max_tokens": 900}; api("llm", {**L, "key": "sk-test"}); strict[0] = 1; push("안녕"); r = wait(1)
        check("까다로운 API 서버도 알아서 맞춤", r and "⚠️" not in r[0][2] and prompts[-1].get("max_completion_tokens") == 900 and keys[-1] == "Bearer sk-test", r)
        n = len(prompts); push("또"); wait(1); check("맞춘 방식을 기억함", len(prompts) > n and all("max_completion_tokens" in x for x in prompts[n:]), len(prompts) - n)
        for code, word in ((401, "API 키"), (402, "잔액"), (429, "한도"), (404, "찾지 못했")):
            strict[0] = code; push("안녕"); r = wait(1); check(f"오류 {code} 를 쉬운 말로", r and word in r[0][2], r)
        strict[0] = 0; check("인터넷 서버는 키가 있어야 함", api("llm", {**L, "base_url": "https://api.openai.com/v1"})[0] == 400 and api("models", {"base_url": "https://api.openai.com/v1"})[0] == 400)
        api("llm", {**L, "base_url": U.replace("127.0.0.1", "localhost") + "/v1"}); push("안녕"); wait(1); check("서버를 바꾸면 예전 키는 안 보냄", keys[-1] is None and not api("state")[1]["has_key"], keys[-1]); api("llm", L)
        api("llm", {**L, "key": "sk-test"}); before = api("state")[1]; c1 = api("llm", {**L, "base_url": "http://127.0.0.1:9/v1", "key": "키 한글"})[0]; c2 = api("llm", {**L, "base_url": "http://127.0.0.1:9/v1", "max_tokens": 5})[0]; after = api("state")[1]
        check("잘못된 입력이면 설정·키를 하나도 안 바꿈", c1 == c2 == 400 and after["llm"] == before["llm"] and after["has_key"] == before["has_key"] == True, (c1, c2, before["llm"], after["llm"]))
        # --- 화면 대화창 ---
        n = len(sent); c, r = api("talk", {"id": "dodam", "say": "화면에서 안녕"}); check("화면에서 바로 대화됨 (텔레그램으로는 안 나감)", c == 200 and [m["me"] for m in r["log"]] == [True, False] and r["log"][1]["text"] == "반가워요." and len(sent) == n, (c, r))
        prompts.clear(); api("talk", {"id": "dodam", "say": "이어서"}); check("화면 대화가 이어짐", any("화면에서 안녕" in json.dumps(b, ensure_ascii=False) for b in prompts)); time.sleep(.5)
        down[0] = True; c, r = api("talk", {"id": "dodam", "say": "실패할 말"}); down[0] = False; check("화면 대화 실패하면 안내하고 기록에 안 남김", c == 400 and "실패할 말" not in json.dumps(api("talk_log", {"id": "dodam"})[1], ensure_ascii=False), (c, r))
        check("화면 대화: 빈 말·없는 캐릭터·열쇠 없음은 거절", api("talk", {"id": "dodam", "say": " "})[0] == api("talk", {"id": "../x", "say": "a"})[0] == 400 and api("talk", {"id": "dodam", "say": "a"}, k="x")[0] == 403)
        check("캐릭터마다 화면 대화가 따로", api("talk_log", {"id": "narae"})[1]["log"] == []); api("talk_reset", {"id": "dodam"}); check("새로 시작하면 화면 대화가 비워짐", api("talk_log", {"id": "dodam"})[1]["log"] == [])
        J = b"\xff\xd8\xff" + b"0" * 300_000; P = "data:image/jpeg;base64," + base64.b64encode(J).decode(); files = lambda: os.listdir(f"{home}/photos") if os.path.isdir(f"{home}/photos") else []
        imgs = lambda b: json.dumps(b).count("image_url\": {"); prompts.clear(); c, r = api("talk", {"id": "dodam", "photo": P}); pn = c == 200 and r["log"][0]["photo"]; check("사진만 보내도 AI 에 전달되고 답함", pn and imgs(prompts[0]) == 1 and len(files()) == 1, (c, str(r)[:200]))
        check("보낸 사진을 다시 보여 줌, 이상한 이름은 거절", api("photo", {"name": pn})[1]["photo"] == P and api("photo", {"name": "../config.env"})[0] == 400)
        prompts.clear(); api("talk", {"id": "dodam", "say": "이건?", "photo": P}); check("사진이 여러 장이면 최근 것만 보냄", imgs(prompts[0]) == 1 and len(files()) == 2)
        check("사진이 아닌 파일은 거절", api("talk", {"id": "dodam", "photo": base64.b64encode(b"<html>").decode()})[0] == 400 and api("talk", {"id": "dodam", "photo": "!!"})[0] == 400)
        blind[0] = True; c, r = api("talk", {"id": "dodam", "say": "봐봐", "photo": P}); blind[0] = False; check("사진을 못 보는 모델이면 안내하고 사진을 안 남김", c == 400 and "사진을 못 보는" in r["error"] and len(files()) == 2, (c, r))
        api("talk_reset", {"id": "dodam"}); check("새로 시작하면 사진 파일도 지워짐", files() == [])
        # --- 텔레그램 사진 ---
        PH = lambda i: [{"file_id": f"s{i}", "file_unique_id": f"u{i}", "width": 90, "height": 60}, {"file_id": f"m{i}", "file_unique_id": f"v{i}", "width": 1280, "height": 853}, {"file_id": f"l{i}", "file_unique_id": f"w{i}", "width": 2560, "height": 1706}]
        prompts.clear(); push(None, photo=PH(1), caption="이거 봐"); r = wait(1); check("텔레그램 사진을 보고 답함 (알맞은 크기로)", len(r) == 1 and "⚠️" not in r[0][2] and imgs(prompts[0]) == 1 and "이거 봐" in json.dumps(prompts[0], ensure_ascii=False) and asked == ["m1"] and len(files()) == 1, (r, asked, files()))
        push(None, photo=PH(2), media_group_id="a"); push(None, photo=PH(3), media_group_id="a"); check("한꺼번에 여러 장이면 한 번만 답함", len(wait(2, 4)) == 1)
        asked.clear(); push(None, photo=PH(4), user=1); check("허락 안 한 사람의 사진은 받지도 않음", wait(1, 2) == [] and asked == [])
        lost[0] = True; push(None, photo=PH(5)); r = wait(1); lost[0] = False; check("사진을 못 받으면 안내", r and "받지 못했어요" in r[0][2], r)
        blind[0] = True; push(None, photo=PH(6)); r = wait(1); push("그냥 얘기하자"); r2 = wait(1); blind[0] = False; check("사진 못 보는 모델이면 안내하고 다음 말은 정상", "사진을 못 보는" in r[0][2] and "⚠️" not in r2[0][2], (r, r2))
        prompts.clear(); push(None, ("jw", "hj"), G, photo=PH(7), caption="나래야 봐"); r = wait(2, 4); check("단톡방 사진도 한 번만 답함", len(r) == 1 and "⚠️" not in r[0][2] and imgs(prompts[0]) == 1, r)
        push("/reset", chat=G); push("/reset"); wait(2); check("/reset 하면 사진 파일도 지워짐", files() == [], files())
        # --- 여럿이 쓸 때 ---
        def sys_of(q): return [b["messages"][0]["content"] for b in prompts if "캐릭터다" in b["messages"][0]["content"]][-1] if q else ""
        def say(*a, n=1, **k): prompts.clear(); push(*a, **k); r = wait(n, 10); return r, sys_of(prompts)
        api("user", {"name": "주인", "about": "비밀소개"}); api("forget", {"all": True}); push("/start", user=5); wait(1); api("allow", {"id": 5})
        for _ in range(4): push("나 춘천 살아"); wait(1)
        st = api("state")[1]; check("기억은 말한 사람 것으로만", [(x["id"], x["who"]) for x in st["notes"]] == [(777, "주인")] and [(x["id"], x["mine"]) for x in st["people"]] == [(777, True), (5, False)], (st["notes"], st["people"]))
        r, s = say("안녕", user=5); check("다른 사람 방엔 내 기억·소개·이름이 안 들어감", r and "춘천" not in s and "비밀소개" not in s and "주인" not in s and "사람5" in s, s)
        r, s = say("안녕"); check("내 방엔 내 기억·소개가 들어감", r and "춘천" in s and "비밀소개" in s, s)
        push("/memory", user=5); r = wait(1); check("/memory 는 자기 것만", r and "없어요" in r[0][2], r); push("/forget all", user=5); wait(1); check("남의 기억은 못 지움", len(api("state")[1]["notes"]) == 1)
        r, s = say("나래야 안녕", ("jw", "hj"), G); check("나만 있는 단톡엔 내 기억이 들어감", r and "춘천" in s, s)
        count[0] = 4; r, s = say("나래야 안녕", ("jw", "hj"), G); check("다른 사람이 있는 단톡엔 개인 기억·소개를 안 넣음", r and "춘천" not in s and "비밀소개" not in s, s)
        push("/memory", chat=G); r = wait(1); check("다른 사람이 있는 단톡에선 /memory 를 안 보여 줌", r and "1:1" in r[0][2] and "춘천" not in r[0][2], r)
        for _ in range(2): push("나래야 나도 춘천", chat=G, user=5); wait(1)
        check("단톡에서 한 말도 말한 사람 것으로", {x["id"] for x in api("state")[1]["notes"]} == {777, 5}, api("state")[1]["notes"]); count[0] = 3
        check("나를 바꿀 수 있음, 허락 안 한 번호는 안 됨", api("owner", {"id": 5})[0] == 200 and [x["id"] for x in api("state")[1]["people"] if x["mine"]] == [5] and api("owner", {"id": 99})[0] == 400); api("owner", {"id": 777})
        api("allow", {"id": 777, "on": False}); check("나를 뺐다고 남이 내가 되지 않음", not any(x["mine"] for x in api("state")[1]["people"])); api("allow", {"id": 777}); api("allow", {"id": 5, "on": False})
        api("user", {"name": "영희", "about": 'a"b\\c'}); u = api("state")[1]["user"]; check("내 소개 저장", u["name"] == "영희" and u["about"] == 'a"b\\c' and u["allowed_ids"] == [777], u)
        p2 = subprocess.run([sys.executable, f"{ROOT}/bot.py"], env={**os.environ, "BOT_HOME": home, "TELEGRAM_API": U, "PYTHONUTF8": "1", "NO_BROWSER": "1", "SETTINGS_PORT": str(PORT)}, capture_output=True, text=True, encoding="utf-8", timeout=20); check("두 번 켜도 하나만 돎", "이미 켜져 있어요" in p2.stdout, p2.stdout + p2.stderr)
        p.terminate(); p.wait(); box["jw"].clear(); box["hj"].clear(); sf = f"{home}/state.json"; d = json.load(open(sf, encoding="utf-8")); d["notes"] = ["예전 기억"]; del d["people"]
        for x in d["rooms"].values(): del x["since"]; x["since_note"] = 3; [m.pop("uid", None) for m in x["log"]]
        json.dump(d, open(sf, "w", encoding="utf-8")); p = start(); push("/memory"); r = wait(1); check("예전 버전의 기억은 주인 것으로 이어짐", r and "예전 기억" in r[0][2], r)
        push("/status"); r = wait(1); check("다시 켜도 됨", r and "캐릭터: " in r[0][2], r)
        prompts.clear(); push("이어서"); wait(1); check("다시 켜도 대화가 이어짐", prompts and "나 춘천 살아" in json.dumps(prompts[0], ensure_ascii=False))
        log.flush(); check("화면 기록에 토큰 없음", "xxxxx" not in open(f"{home}/log", encoding="utf-8").read())
finally:
    p.terminate(); p.wait(); log.flush(); txt = open(f"{home}/log", encoding="utf-8").read()
    if bad or LIVE: print(txt[-1500:])
    shutil.rmtree(home)
print(f"\n통과 {ok} / 실패 {bad}"); sys.exit(bool(bad))
