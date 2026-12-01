"""Community bot: score predictions (ntfy -> preds_state.json -> leaderboard.json) and gather movie requests (-> requests.json)."""
import json, time, urllib.request, re, datetime

PRED = "https://ntfy.sh/aslive-pred-17bb6c9c50"
REQ = "https://ntfy.sh/aslive-req-79fe28b1fa"
ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/summary?event={id}"

def load(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d

def save(p, o):
    open(p, "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False, indent=1))

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "aslive-bot"}), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def poll(topic, since):
    out = []
    try:
        for line in get(f"{topic}/json?poll=1&since={since}").splitlines():
            m = json.loads(line)
            if m.get("event") == "message": out.append(m)
    except Exception as e:
        print("poll error", topic, e)
    return out

def predictions():
    st = load("preds_state.json", {"since": "13h", "users": {}, "preds": {}, "results": {}})
    msgs = poll(PRED, st["since"])
    for m in msgs:
        try: p = json.loads(m["message"])
        except Exception: continue
        u, mid = str(p.get("u", ""))[:16], str(p.get("id", ""))
        if not re.fullmatch(r"[0-9a-f]{16}", u) or not mid.isdigit(): continue
        k = int(p.get("k", 0))
        if m["time"] * 1000 > k + 60000: continue          # sent after kick-off
        h, a = int(p.get("h", -1)), int(p.get("a", -1))
        if not (0 <= h <= 30 and 0 <= a <= 30): continue
        name = re.sub(r"\s+", " ", str(p.get("n", "")))[:16].strip() or "مشترك"
        st["users"][u] = name
        st["preds"].setdefault(mid, {"lg": str(p.get("lg", ""))[:20], "k": k, "by": {}})["by"][u] = [h, a]
    if msgs: st["since"] = msgs[-1]["id"]
    now = time.time() * 1000
    for mid, g in st["preds"].items():
        if mid in st["results"] or g["k"] > now - 100 * 60000: continue
        try:
            j = json.loads(get(ESPN.format(lg=g["lg"], id=mid)))
            comp = j["header"]["competitions"][0]
            if not comp["status"]["type"].get("completed"): 
                if g["k"] < now - 3 * 86400000: st["results"][mid] = None   # never finished (postponed)
                continue
            sc = {c["homeAway"]: int(c.get("score", 0)) for c in comp["competitors"]}
            st["results"][mid] = [sc["home"], sc["away"]]
            print("result", mid, st["results"][mid])
        except Exception as e:
            print("espn", mid, e)
    # tables
    month = datetime.datetime.utcnow().strftime("%Y-%m")
    tot, mon = {}, {}
    for mid, g in st["preds"].items():
        r = st["results"].get(mid)
        if not r: continue
        mm = datetime.datetime.utcfromtimestamp(g["k"] / 1000).strftime("%Y-%m")
        for u, (h, a) in g["by"].items():
            p = 3 if [h, a] == r else (1 if (h > a) - (h < a) == (r[0] > r[1]) - (r[0] < r[1]) else 0)
            for t, ok in ((tot, True), (mon, mm == month)):
                if not ok: continue
                e = t.setdefault(u, [0, 0, 0]); e[0] += p; e[1] += p == 3; e[2] += 1
    def table(t):
        rows = [{"u": u, "n": st["users"].get(u, "مشترك"), "p": v[0], "x": v[1], "c": v[2]} for u, v in t.items()]
        return sorted(rows, key=lambda r: (-r["p"], -r["x"], r["c"]))[:500]
    # drop very old predictions to keep the file small
    cut = now - 120 * 86400000
    st["preds"] = {k: v for k, v in st["preds"].items() if v["k"] > cut}
    st["results"] = {k: v for k, v in st["results"].items() if k in st["preds"]}
    save("preds_state.json", st)
    save("leaderboard.json", {"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "month_key": month, "month": table(mon), "all": table(tot)})

def requests_():
    st = load("requests.json", {"since": "13h", "items": []})
    msgs = poll(REQ, st.get("since", "13h"))
    idx = {i["key"]: i for i in st["items"]}
    for m in msgs:
        try: p = json.loads(m["message"])
        except Exception: continue
        t = re.sub(r"\s+", " ", str(p.get("t", ""))).strip()[:80]
        if len(t) < 2: continue
        key = re.sub(r"[^\w؀-ۿ]+", "", t.lower())
        u = str(p.get("u", ""))[:16]
        it = idx.get(key)
        if not it:
            it = idx[key] = {"key": key, "t": t, "k": str(p.get("k", "فلم"))[:10], "c": 0, "users": [], "first": m["time"], "last": m["time"]}
        if u not in it["users"]:
            it["users"].append(u); it["c"] += 1
        it["last"] = m["time"]
    if msgs: st["since"] = msgs[-1]["id"]
    st["items"] = sorted(idx.values(), key=lambda i: (-i["c"], -i["last"]))[:300]
    save("requests.json", st)
    print("requests", len(st["items"]), "+", len(msgs))

predictions()
requests_()
