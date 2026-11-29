"""A&S Live — auto gold coins for "ادعُ أصدقائك".
The app posts {"code","user","trial","created"} to an ntfy.sh topic when a NEW paid account
that used an invite code logs in. This script (run by GitHub Actions every 15 min) reads the
topic, checks each entry and adds one coin per new account to coins.json."""
import json, re, time, urllib.request, zlib

TOPIC = "aslive-inv-e07b5415e9b0"
NEW_DAYS = 7


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def own_code(user):
    n = zlib.crc32(("aslive:" + user).encode("utf-8")) & 0xFFFFFFFF
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    s = ""
    while n:
        n, r = divmod(n, 36)
        s = digits[r] + s
    s = (s or "0").upper().rjust(6, "0")
    return "AS" + s


coins = load("coins.json", {})
uses = load("discount_uses.json", {})
credits = load("credits.json", {"since": "", "users": {}})
since = credits.get("since") or "13h"
url = "https://ntfy.sh/%s/json?poll=1&since=%s" % (TOPIC, since)
raw = urllib.request.urlopen(url, timeout=30).read().decode("utf-8")

changed = False
for line in raw.splitlines():
    try:
        ev = json.loads(line)
    except Exception:
        continue
    if ev.get("event") != "message":
        continue
    credits["since"] = ev.get("id", credits.get("since", ""))
    changed = True
    try:
        m = json.loads(ev.get("message", "{}"))
    except Exception:
        continue
    if m.get("t") == "dcode":
        # discount code used on an order: remember the device (codes may be limited to N devices)
        dc = str(m.get("code", "")).strip()
        dev = str(m.get("dev", "")).strip()
        if re.fullmatch(r"[0-9A-Za-z_-]{2,40}", dc) and re.fullmatch(r"[0-9a-z]{1,16}", dev):
            lst = uses.setdefault(dc, [])
            if dev not in lst:
                lst.append(dev)
                print("discount", dc, len(lst))
        continue
    code = str(m.get("code", "")).strip().upper()
    user = str(m.get("user", "")).strip()
    if not re.fullmatch(r"AS[0-9A-Z]{6,8}", code) or not re.fullmatch(r"[0-9A-Za-z_.@-]{3,40}", user):
        continue
    if m.get("t") == "redeem":
        # owner sent his coins to WhatsApp: back to zero, keep a record
        if own_code(user) != code:
            continue
        n = int(coins.get(code, 0) or 0)
        if n <= 0:
            continue
        coins[code] = 0
        credits.setdefault("redeemed", []).append({"code": code, "user": user, "coins": n,
            "time": time.strftime("%Y-%m-%d %H:%M", time.gmtime(ev.get("time", time.time())))})
        for u, o in list(credits["users"].items()):
            if o.get("code") == code and not o.get("redeemed"):
                o["redeemed"] = True
        print("redeem", code, n)
        continue
    if user in credits["users"] or own_code(user) == code:
        continue
    if str(m.get("trial", "0")) == "1":
        continue
    try:
        created = int(m.get("created", 0))
    except Exception:
        created = 0
    if created and time.time() - created > NEW_DAYS * 86400:
        continue
    credits["users"][user] = {"code": code, "time": time.strftime("%Y-%m-%d %H:%M", time.gmtime(ev.get("time", time.time())))}
    coins[code] = int(coins.get(code, 0) or 0) + 1
    print("credit", code, "<-", user)

if changed:
    with open("coins.json", "w", encoding="utf-8") as f:
        json.dump(coins, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open("credits.json", "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open("discount_uses.json", "w", encoding="utf-8") as f:
        json.dump(uses, f, ensure_ascii=False, indent=2)
        f.write("\n")
