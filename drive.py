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
    import json, html
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    time.sleep(12)
    sh("root"); time.sleep(3)
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    ctl = {"sections": {}, "brand": {"name": "A&S PRO", "name_color": "#FFD400", "menu_bg": "#E6400010", "menu_text": "#FFD400", "menu_icon": "#FFD400", "bg_color": "#0E4D1E", "ticker_bg": "#EE004422", "ticker_label_bg": "#FFFF8800", "ticker_text": "#FFFFFFFF", "ticker_label": "📢 جديد", "enter_text": "ادخل الآن", "enter_color": "#FF0077FF", "logo": "https://raw.githubusercontent.com/ali1990132-ctrl/ASLive-new/main/ads/ad-1796519903906.png"}}
    xml = "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n<string name=\"control\">" + html.escape(json.dumps(ctl)) + "</string>\n</map>\n"
    p = os.path.join(OUT, "kx_pay.xml"); open(p, "w").write(xml)
    sh("push", p, "/data/local/tmp/kx_pay.xml")
    d = "/data/data/" + PKG + "/shared_prefs"
    uid = sh("shell", "stat", "-c", "%u", "/data/data/" + PKG).strip()
    sh("shell", "mkdir", "-p", d)
    sh("shell", "cp", "/data/local/tmp/kx_pay.xml", d + "/kx_pay.xml")
    sh("shell", "chown", uid + ":" + uid, d + "/kx_pay.xml")
    sh("shell", "chmod", "660", d + "/kx_pay.xml")
    sh("logcat", "-c")
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(10)
    shot("s1_login"); report("s1_login")
    sh("shell", "am", "start", "-n", PKG + "/com.mbm_soft.maxshowtv.ui.home.HomeActivity"); time.sleep(14)
    tap("لاحقاً", 2); shot("s1b_ad"); tap("ادخل الآن", 2); tap("دخول للتطبيق", 2); time.sleep(4); shot("s2_home"); report("s2_home")
    with open(os.path.join(OUT, "log_kx.txt"), "w") as f: f.write(sh("logcat", "-d", "-s", "KX:*"))
    with open(os.path.join(OUT, "prefs_after.xml"), "w") as f: f.write(sh("shell", "cat", d + "/kx_pay.xml") + "\n----\n" + sh("shell", "ls", d))
    with open(os.path.join(OUT, "crash.txt"), "w") as f: f.write(sh("logcat", "-d", "-b", "crash"))

try:
    main()
except Exception:
    traceback.print_exc()
