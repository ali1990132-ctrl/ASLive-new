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
    m = re.search(r"(\d+)x(\d+)", sh("shell", "wm", "size")); return int(m.group(1)), int(m.group(2))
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
    W, H = size(); sh("shell", "input", "swipe", str(W // 2), str(int(H * .8)), str(W // 2), str(int(H * .25)), "400"); time.sleep(1.5)
def back(): sh("shell", "input", "keyevent", "4"); time.sleep(2)

def main():
    sh("shell", "pm", "grant", PKG, "android.permission.POST_NOTIFICATIONS")
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    if "tv" in OUT: sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LEANBACK_LAUNCHER", "1")
    time.sleep(25)
    for _ in range(3):  # permission / system dialogs
        for t in ["Allow", "السماح", "ALLOW", "While using"]:
            if find(t): tap(t)
    shot("01_login"); report("01_login")
    scroll_down(); shot("02_login_scrolled"); report("02_login_scrolled")
    if tap("إظهار الهوست"): shot("03_host_field"); report("03_host_field")
    if tap("التفعيل من الموبايل", 3): shot("04_mobile_activation"); report("04_mobile_activation"); back(); time.sleep(1)
    # prices: choose plan + method, then activate
    tap("شهر واحد", 1); tap("زين كاش", 1)
    if tap("✅  تفعيل", 3, True) or tap("تفعيل", 3, True):
        shot("05_payment"); report("05_payment")
        scroll_down(); shot("06_payment_scrolled"); report("06_payment_scrolled")
        scroll_down(); shot("07_payment_bottom"); report("07_payment_bottom")
        back()
    tap("تحويل آسيا", 1)
    if tap("✅  تفعيل", 3, True):
        shot("08_payment_asia"); report("08_payment_asia"); back()
    sh("shell", "logcat", "-d", "-b", "crash")
    with open(os.path.join(OUT, "crash.txt"), "w") as f: f.write(sh("logcat", "-d", "-b", "crash"))
    with open(os.path.join(OUT, "logcat_app.txt"), "w") as f: f.write(sh("logcat", "-d", "*:E")[-60000:])
try:
    main()
except Exception:
    traceback.print_exc()
