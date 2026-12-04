"""Social bot for "مشتركين A&S": gathers posts/likes/comments/reports from an ntfy topic into social.json,
with Arabic word moderation (flagged posts hidden pending admin review) and auto-hide on repeated reports."""
import json, re, urllib.request

TOPIC = "https://ntfy.sh/aslive-social-6f2a9c"
FILE = "social.json"
MAX_POSTS = 200
REPORTS_HIDE = 3           # auto-hide a post after this many distinct reports
BLOCK = ["كلب", "حمار", "عرص", "منيوك", "قحبة", "شرموط", "خول", "زق", "طيز",
         "كس", "لوطي", "نجس", "منياك", "واطي"]
# links are not allowed at all in posts/comments
LINK = re.compile(r"(https?://|www\.|t\.me/|wa\.me/|@[\w.]+|[\w-]+\.(com|net|org|io|me|tv|co|ly|info|link|xyz|ir|iq|ru|app|site|online|store|shop|click|vip|live|cc|biz))", re.I)


def load():
    try:
        return json.load(open(FILE, encoding="utf-8"))
    except Exception:
        return {"posts": [], "banned": [], "since": "6h"}


def save(o):
    open(FILE, "w", encoding="utf-8").write(json.dumps(o, ensure_ascii=False, indent=1))


def poll(since):
    out = []
    try:
        req = urllib.request.Request(f"{TOPIC}/json?poll=1&since={since}",
                                     headers={"User-Agent": "aslive-social"})
        with urllib.request.urlopen(req, timeout=40) as r:
            for line in r.read().decode("utf-8", "replace").splitlines():
                try:
                    m = json.loads(line)
                    if m.get("event") == "message":
                        out.append(m)
                except Exception:
                    pass
    except Exception as e:
        print("poll error", e)
    return out


def blocked(t):
    """reject outright: profanity or any link."""
    t = t or ""
    if any(w in t.lower() for w in BLOCK):
        return True
    if LINK.search(t):
        return True
    return False


def clean_name(n):
    n = (n or "مشترك").strip()[:24]
    return n if n else "مشترك"


def find(posts, pid):
    for p in posts:
        if p.get("id") == pid:
            return p
    return None


def run():
    st = load()
    posts = st.get("posts", [])
    banned = set(st.get("banned", []))
    msgs = poll(st.get("since", "6h"))
    last = 0
    for m in msgs:
        last = max(last, m.get("time", 0))
        try:
            p = json.loads(m["message"])
        except Exception:
            continue
        u = str(p.get("u", ""))
        if not re.fullmatch(r"[0-9a-f]{16}", u) or u in banned:
            continue
        t = p.get("t")
        if t == "post":
            x = str(p.get("x", ""))[:500].strip()
            if len(x) < 2 or blocked(x):
                continue          # links / profanity rejected outright
            pid = f"{m['time']}-{u[:4]}"
            posts.insert(0, {"id": pid, "u": u, "n": clean_name(p.get("n")),
                             "x": x, "t": m["time"], "l": 0, "lb": [], "c": [],
                             "reports": [], "h": False})
        elif t == "like":
            po = find(posts, str(p.get("id", "")))
            if po and u not in po.get("lb", []):
                po.setdefault("lb", []).append(u)
                po["l"] = len(po["lb"])
        elif t == "comment":
            po = find(posts, str(p.get("id", "")))
            x = str(p.get("x", ""))[:300].strip()
            if po and x and not blocked(x):
                po.setdefault("c", []).append({"u": u, "n": clean_name(p.get("n")),
                                               "x": x, "t": m["time"]})
                po["c"] = po["c"][-100:]
        elif t == "report":
            po = find(posts, str(p.get("id", "")))
            if po and u not in po.get("reports", []):
                po.setdefault("reports", []).append(u)
                if len(po["reports"]) >= REPORTS_HIDE:
                    po["h"] = True          # hidden pending admin review
    st["posts"] = posts[:MAX_POSTS]
    st["banned"] = sorted(banned)
    if last:
        st["since"] = str(last + 1)
    save(st)
    print(f"social: {len(st['posts'])} posts, {len(msgs)} new events")


if __name__ == "__main__":
    run()
