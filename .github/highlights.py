"""Collect match highlights from official YouTube channels (RSS, no API key) into highlights.json.
Only videos whose owner allows embedding are kept (checked through oEmbed), so the app can play them
in YouTube's own player. Channels are listed in highlights_channels.json: [{"h": "@handle", "lg": "اسم"}]."""
import json, re, os, sys, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
KEYS = re.compile(r"highlight|ملخص|أهداف|اهداف|resumen|sintesi|résumé|resume|zusammenfassung|extended|all goals", re.I)
SKIP = re.compile(r"ENILIVE|#shorts|podcast|press conference|interview|training|live stream|preview|reaction", re.I)

def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def channel_id(handle, cache):
    if handle in cache: return cache[handle]
    if handle.startswith("UC"): return handle
    html = get("https://www.youtube.com/" + handle)
    m = re.search(r'"externalId":"(UC[\w-]{22})"', html) or re.search(r'channel_id=(UC[\w-]{22})', html) or re.search(r'"browseId":"(UC[\w-]{22})"', html)
    if not m: raise RuntimeError("no channel id")
    cache[handle] = m.group(1)
    return m.group(1)

def embeddable(vid):
    try:
        get("https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote("https://www.youtube.com/watch?v=" + vid), 15)
        return True
    except Exception:
        return False

def main():
    chans = json.load(open("highlights_channels.json", encoding="utf-8"))
    try: old = json.load(open("highlights.json", encoding="utf-8"))
    except Exception: old = {"items": [], "ids": {}}
    cache = old.get("ids", {})
    known = {i["v"]: i for i in old.get("items", [])}
    bad = set(old.get("blocked", []))
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}
    for c in chans:
        try:
            cid = channel_id(c["h"], cache)
            feed = ET.fromstring(get("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid))
            n = 0
            for e in feed.findall("a:entry", ns):
                vid = e.find("yt:videoId", ns).text
                title = e.find("a:title", ns).text or ""
                if vid in known or vid in bad: continue
                if not KEYS.search(title) or SKIP.search(title): continue
                if "/shorts/" in (e.find("a:link", ns).get("href") or ""): continue
                if not embeddable(vid): bad.add(vid); continue
                known[vid] = {"v": vid, "t": title.strip(), "ch": feed.find("a:title", ns).text, "lg": c.get("lg", ""),
                              "d": e.find("a:published", ns).text}
                n += 1
            print(f"{c['h']:<22} {cid} +{n}")
        except Exception as ex:
            print(f"{c['h']:<22} ERROR {ex}")
        time.sleep(1)
    items = sorted(known.values(), key=lambda i: i["d"], reverse=True)[:120]
    out = {"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "items": items, "ids": cache, "blocked": sorted(bad)[-400:]}
    s = json.dumps(out, ensure_ascii=False, indent=1)
    if json.dumps(old.get("items")) != json.dumps(items) or old.get("ids") != cache:
        open("highlights.json", "w", encoding="utf-8").write(s)
        print("written", len(items))
    else:
        print("no change")

main()
