"""Catalog bot: pulls the A&S Xtream server's VOD (movies/clips) list into catalog.json so the admin panel
can curate items into the VIP (أفلام حصرية) section by reference — no re-upload. Credentials come from
GitHub Actions secrets (XTREAM_URL / XTREAM_USER / XTREAM_PASS), fetched server-side (no browser CORS)."""
import os, json, urllib.request, urllib.parse

BASE = os.environ.get("XTREAM_URL", "").strip().rstrip("/")
USER = os.environ.get("XTREAM_USER", "").strip()
PASS = os.environ.get("XTREAM_PASS", "").strip()
MAX = 6000


UAS = [
    "IPTVSmartersPro",
    "VLC/3.0.20 LibVLC/3.0.20",
    "okhttp/4.9.3",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Lavf/58.76.100",
]
GOOD_UA = [None]  # the first UA that worked


def fetch(url):
    uas = ([GOOD_UA[0]] if GOOD_UA[0] else []) + [u for u in UAS if u != GOOD_UA[0]]
    last = None
    for ua in uas:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read().decode("utf-8", "replace")
            GOOD_UA[0] = ua
            return data
        except Exception as e:
            last = e
    raise last


def api(action, extra=""):
    url = f"{BASE}/player_api.php?username={urllib.parse.quote(USER)}&password={urllib.parse.quote(PASS)}&action={action}{extra}"
    return json.loads(fetch(url))


def save(out):
    json.dump(out, open("catalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def run():
    out = {"ready": False, "movies": [], "cats": {}, "count": 0, "diag": {}}
    out["diag"]["url_set"] = bool(BASE)
    out["diag"]["user_set"] = bool(USER)
    out["diag"]["pass_set"] = bool(PASS)
    if not (BASE and USER and PASS):
        out["note"] = "ناقص أحد الأسرار: " + ", ".join(
            [n for n, v in [("XTREAM_URL", BASE), ("XTREAM_USER", USER), ("XTREAM_PASS", PASS)] if not v])
        save(out)
        print("missing:", out["note"])
        return
    # 1) auth check
    try:
        info = api("")
        ui = info.get("user_info", {}) if isinstance(info, dict) else {}
        out["diag"]["ua"] = GOOD_UA[0]
        out["diag"]["auth"] = ui.get("auth")
        out["diag"]["status"] = ui.get("status")
        out["diag"]["active_cons"] = ui.get("active_cons")
        if str(ui.get("auth")) != "1":
            out["note"] = "فشل تسجيل الدخول للسيرفر — تأكد من اليوزر/الباس/الرابط. الرد: " + str(info)[:150]
            save(out)
            print("auth failed")
            return
    except Exception as e:
        out["note"] = "تعذّر الاتصال بالسيرفر (" + BASE + "): " + str(e)[:150]
        save(out)
        print("conn err", e)
        return
    # 2) categories
    try:
        for c in api("get_vod_categories"):
            out["cats"][str(c.get("category_id"))] = c.get("category_name", "")
    except Exception as e:
        out["diag"]["cats_err"] = str(e)[:120]
    # 3) movies
    try:
        vod = api("get_vod_streams")
        out["diag"]["vod_type"] = type(vod).__name__
        if isinstance(vod, list):
            for v in vod:
                out["movies"].append({
                    "id": str(v.get("stream_id")),
                    "n": v.get("name", ""),
                    "e": v.get("container_extension", "mp4"),
                    "c": str(v.get("category_id", "")),
                    "p": v.get("stream_icon", "") or "",
                })
        else:
            out["diag"]["vod_raw"] = str(vod)[:150]
    except Exception as e:
        out["diag"]["vod_err"] = str(e)[:150]
    out["movies"] = out["movies"][:MAX]
    out["count"] = len(out["movies"])
    out["ready"] = out["count"] > 0
    if out["count"] == 0 and "note" not in out:
        out["note"] = "الاتصال نجح بس ما رجعت أفلام (VOD). قد يكون خطك ما عنده قسم أفلام، أو الأفلام بصيغة مختلفة."
    save(out)
    print("catalog movies:", out["count"])


if __name__ == "__main__":
    run()
