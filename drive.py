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
    MX = "com.mbm_soft.maxshowtv"
    print(sh("install", "-r", "-g", "base4.apk"))
    sh("shell", "monkey", "-p", MX, "-c", "android.intent.category.LAUNCHER", "1")
    time.sleep(18)
    shot("b1_orig_launch"); report("b1_orig_launch")
    # fill the first two EditTexts with fake creds, then press the activate button
    r = dump()
    eds = [n for n in nodes(r) if n.get("class") == "android.widget.EditText"]
    print("orig editTexts:", len(eds))
    def tapnode(n):
        b = n.get("bounds","")
        import re as _re
        m = _re.findall(r"\d+", b)
        if len(m) >= 4:
            x = (int(m[0]) + int(m[2])) // 2; y = (int(m[1]) + int(m[3])) // 2
            sh("shell", "input", "tap", str(x), str(y)); time.sleep(1); return True
        return False
    if len(eds) >= 1 and tapnode(eds[0]): sh("shell", "input", "text", "testuser"); time.sleep(1)
    sh("shell", "input", "keyevent", "4"); time.sleep(1)
    r = dump(); eds = [n for n in nodes(r) if n.get("class") == "android.widget.EditText"]
    if len(eds) >= 2 and tapnode(eds[1]): sh("shell", "input", "text", "testpass"); time.sleep(1)
    sh("shell", "input", "keyevent", "4"); time.sleep(1)
    shot("b2_orig_filled")
    ok = tap("ACTIVATE", 3) or tap("تفعيل", 3) or tap("Activate", 3)
    print("orig activate tapped:", ok)
    time.sleep(12)
    shot("b3_orig_after"); report("b3_orig_after")

try:
    main()
except Exception:
    traceback.print_exc()
# rt 1796672446
