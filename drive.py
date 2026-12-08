import subprocess, time, re, sys, os, traceback, xml.etree.ElementTree as ET
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
sys.stdout = open(os.path.join(OUT, "drive_log.txt"), "w", buffering=1)
sys.stderr = sys.stdout
PKG = "com.alijamal.aslive2"
def sh(*a, check=False):
    r = subprocess.run(["adb"] + list(a), capture_output=True)
    return r.stdout.decode("utf-8", "ignore")
def shot(name):
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)
    print("shot", name, flush=True)
def dump():
    sh("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    x = sh("shell", "cat", "/sdcard/ui.xml")
    try:
        return ET.fromstring(x[x.index("<?xml"):] if "<?xml" in x else x)
    except Exception as e:
        print("dump fail", e); return None
def nodes(root):
    return [] if root is None else list(root.iter("node"))
def find(text, root=None, exact=False):
    root = dump() if root is None else root
    for n in nodes(root):
        t = (n.get("text") or "") + " " + (n.get("content-desc") or "") + " " + (n.get("hint") or "")
        if (exact and ((n.get("text") or "").strip() == text)) or (not exact and text in t):
            b = re.findall(r"\d+", n.get("bounds"))
            x1, y1, x2, y2 = map(int, b)
            return (x1 + x2) // 2, (y1 + y2) // 2, (x1, y1, x2, y2)
    return None
def tap(text, wait=2.0, exact=False):
    p = find(text, exact=exact)
    if not p:
        print("NOT FOUND:", text, flush=True); return False
    sh("shell", "input", "tap", str(p[0]), str(p[1])); time.sleep(wait); return True
def size():
    r = dump()
    b = list(map(int, re.findall(r"\d+", r.find("node").get("bounds")))) if r is not None and r.find("node") is not None else [0, 0, 1080, 1920]
    return b[2], b[3]
def report(name):
    root = dump()
    W, H = size()
    with open(os.path.join(OUT, name + ".txt"), "w") as f:
        for n in nodes(root):
            t = (n.get("text") or "").replace("\n", " ")
            if not t and n.get("clickable") != "true": continue
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
            flag = ""
            if x2 - x1 <= 2 or y2 - y1 <= 2: flag = "  <<ZERO-SIZE"
            f.write("%s [%d,%d,%d,%d] %s %s%s\n" % (n.get("class", "").split(".")[-1], x1, y1, x2, y2, "C" if n.get("clickable") == "true" else "-", t[:70], flag))
def scroll_down():
    W, H = size(); sh("shell", "input", "swipe", str(int(W * .25)), str(int(H * .8)), str(int(W * .25)), str(int(H * .3)), "500"); time.sleep(1.5)
def back(): sh("shell", "input", "keyevent", "4"); time.sleep(2)

def main():
    import hashlib, json, base64, urllib.request
    sh("root"); time.sleep(4)
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(10)
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    acc = "test12345"
    me = hashlib.sha256(("as-social-" + acc).encode()).hexdigest()[:16]
    peer = "peer000000000001"
    dms = json.dumps([{"u": peer, "n": "fox"}])
    xml = "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n<string name=\"acc_user\">" + acc + "</string>\n<string name=\"acc_status\">Active</string>\n<string name=\"dms\">" + dms.replace('"', '&quot;') + "</string>\n</map>\n"
    b = base64.b64encode(xml.encode()).decode()
    d = "/data/data/" + PKG + "/shared_prefs"
    print(sh("shell", "mkdir -p " + d + " && echo " + b + " | base64 -d > " + d + "/kx_pay.xml && chmod 666 " + d + "/kx_pay.xml && cat " + d + "/kx_pay.xml"))
    lo, hi = sorted([me, peer])
    topic = "https://ntfy.sh/aslive-dm-" + lo + "-" + hi
    req = urllib.request.Request(topic, data=json.dumps({"u": peer, "n": "fox", "x": "مرحبا — رسالة تجربة والتطبيق مسكّر"}).encode(), method="POST")
    for k in range(8):
        try:
            req = urllib.request.Request(topic, data=json.dumps({"u": peer, "n": "fox", "x": "مرحبا — رسالة تجربة والتطبيق مسكّر"}).encode(), method="POST", headers={"User-Agent": "Mozilla/5.0 (Android)"})
            print("posted", urllib.request.urlopen(req, timeout=15).status, topic); break
        except Exception as e:
            print("post fail", e); time.sleep(15)
    time.sleep(3)
    print(sh("shell", "am", "broadcast", "-f", "32", "-n", PKG + "/com.kara.xt.SocialAlarm"))
    time.sleep(20)
    with open(os.path.join(OUT, "notif.txt"), "w") as f: f.write(sh("shell", "dumpsys", "notification", "--noredact"))
    sh("shell", "cmd", "statusbar", "expand-notifications"); time.sleep(3); shot("n1_shade")
    print(sh("shell", "cat " + d + "/kx_pay.xml"))
    with open(os.path.join(OUT, "crash.txt"), "w") as f: f.write(sh("logcat", "-d", "-b", "crash"))

try:
    main()
except Exception:
    traceback.print_exc()
# rt 1796672446
