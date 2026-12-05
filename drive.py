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
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    time.sleep(12)
    sh("root"); time.sleep(3)
    sh("logcat", "-c")
    sh("shell", "am", "start", "-n", PKG + "/com.mbm_soft.maxshowtv.ui.home.HomeActivity"); time.sleep(14)
    tap("لاحقاً", 3); tap("دخول للتطبيق", 3); time.sleep(1); shot("t1_menu"); report("t1_menu")
    # 1) side menu: tap المباريات
    for _ in range(3):
        if find("المباريات", exact=True): break
        sh("shell", "input", "swipe", "260", "900", "260", "300", "500"); time.sleep(1.5)
    if tap("المباريات", 6, True):
        shot("t2_after_matches_tap"); report("t2_after_matches_tap")
    with open(os.path.join(OUT, "log_matches_menu.txt"), "w") as f: f.write(sh("logcat", "-d", "-t", "400"))
    back(); time.sleep(2)
    # 2) حسابي → المباريات tile
    sh("logcat", "-c")
    sh("shell", "am", "start", "-n", PKG + "/com.mbm_soft.maxshowtv.ui.home.HomeActivity"); time.sleep(8)
    for _ in range(3):
        if find("حسابي", exact=True): break
        sh("shell", "input", "swipe", "260", "300", "260", "900", "500"); time.sleep(1.5)
    tap("دخول للتطبيق", 3)
    if tap("حسابي", 6, True):
        shot("t3_account"); report("t3_account")
        for _ in range(4):
            if find("المباريات"): break
            scroll_down()
        if tap("المباريات", 6):
            shot("t4_after_tile"); report("t4_after_tile")
    with open(os.path.join(OUT, "log_matches_tile.txt"), "w") as f: f.write(sh("logcat", "-d", "-t", "600"))
    # 3) deep link straight to matches
    sh("logcat", "-c")
    sh("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "aslive://open?t=matches", PKG); time.sleep(12)
    shot("t5_deeplink"); report("t5_deeplink")
    with open(os.path.join(OUT, "log_deeplink.txt"), "w") as f: f.write(sh("logcat", "-d", "-t", "400"))
    with open(os.path.join(OUT, "crash.txt"), "w") as f: f.write(sh("logcat", "-d", "-b", "crash"))

try:
    main()
except Exception:
    traceback.print_exc()
