"""Catalog bot: pulls the A&S Xtream server's VOD (movies/clips) list into catalog.json so the admin panel
can curate items into the VIP (أفلام حصرية) section by reference — no re-upload. Credentials come from
GitHub Actions secrets (XTREAM_URL / XTREAM_USER / XTREAM_PASS), fetched server-side (no browser CORS)."""
import os, json, urllib.request, urllib.parse

BASE = os.environ.get("XTREAM_URL", "").strip().rstrip("/")
USER = os.environ.get("XTREAM_USER", "").strip()
PASS = os.environ.get("XTREAM_PASS", "").strip()
MAX = 6000


def api(action, extra=""):
    url = f"{BASE}/player_api.php?username={urllib.parse.quote(USER)}&password={urllib.parse.quote(PASS)}&action={action}{extra}"
    req = urllib.request.Request(url, headers={"User-Agent": "aslive-catalog"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def run():
    out = {"ready": False, "movies": [], "cats": {}, "count": 0}
    if not (BASE and USER and PASS):
        out["note"] = "أضف XTREAM_URL و XTREAM_USER و XTREAM_PASS كـ GitHub Secrets حتى يسحب البوت القائمة."
        json.dump(out, open("catalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print("no credentials set")
        return
    try:
        for c in api("get_vod_categories"):
            out["cats"][str(c.get("category_id"))] = c.get("category_name", "")
    except Exception as e:
        print("cats err", e)
    try:
        for v in api("get_vod_streams"):
            out["movies"].append({
                "id": str(v.get("stream_id")),
                "n": v.get("name", ""),
                "e": v.get("container_extension", "mp4"),
                "c": str(v.get("category_id", "")),
                "p": v.get("stream_icon", "") or "",
            })
    except Exception as e:
        print("vod err", e)
    out["movies"] = out["movies"][:MAX]
    out["count"] = len(out["movies"])
    out["ready"] = out["count"] > 0
    json.dump(out, open("catalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("catalog movies:", out["count"])


if __name__ == "__main__":
    run()
