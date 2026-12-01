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
    sh("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "aslive://open?t=matches", PKG); time.sleep(12)
    if tap("الملخصات", 3):
        time.sleep(8); shot("h1_list"); report("h1_list")
        r = dump()
        cards = [n for n in nodes(r) if n.get("clickable") == "true" and n.get("class", "").endswith("LinearLayout")]
        big = [c for c in cards if (lambda b: (b[3]-b[1]) > 150)(list(map(int, re.findall(r"\d+", c.get("bounds")))))]
        if big:
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", big[0].get("bounds")))
            sh("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2)); time.sleep(20)
            shot("h2_play"); time.sleep(10); shot("h3_play")
            import subprocess
            with open(os.path.join(OUT, "yt_debug.txt"), "w") as f:
                f.write(subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "pages %{http_code}\n", "https://ali1990132-ctrl.github.io/ASLive-new/yt.html?v=x"], capture_output=True, text=True).stdout)
                f.write(sh("shell", "dumpsys", "package", "com.google.android.webview")[:0] + sh("shell", "dumpsys package com.google.android.webview | grep versionName"))
                f.write(sh("logcat", "-d", "-s", "chromium:*", "cr_*:*", "Console:*")[-6000:])
            back(); time.sleep(2)
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    sh("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "aslive://open?t=games", PKG); time.sleep(15)
    shot("g1_games"); report("g1_games")
    for name, tag in [("معركة الدبابات", "t"), ("حرب الطيارات", "p"), ("مغامرة القفز", "j")]:
        if tap(name, 3):
            time.sleep(3); sh("shell", "input", "keyevent", "KEYCODE_ENTER"); time.sleep(1)
            for k in ["DPAD_RIGHT"] * 6 + ["DPAD_UP"] * 3 + ["DPAD_CENTER"] * 3:
                sh("shell", "input", "keyevent", "KEYCODE_" + k)
            time.sleep(4); shot("r_" + tag + "1"); time.sleep(6); shot("r_" + tag + "2")
            back(); time.sleep(2)
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    sh("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "aslive://open?t=vip", PKG); time.sleep(15)
    shot("v1_vip"); report("v1_vip")
    if tap("فلم حصري", 3): shot("v2_locked"); report("v2_locked")
    if tap("اشترك VIP حتى", 3): shot("v3_plans"); report("v3_plans")
    back()
    shot("v3b_after_back")
    if tap("Big Buck", 3):
        shot("v4_free"); report("v4_free")
        if tap("▶  تشغيل", 25, True): shot("v5_play"); time.sleep(6); shot("v6_play")
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(15)
    tap("لاحقاً", 3)
    shot("a0_login"); report("a0_login")
    if tap("الدعم الفني", 5):
        shot("a1_chat"); report("a1_chat")
        tap("شنو الأسعار؟", 2); time.sleep(40)
        shot("a2_answer"); report("a2_answer")
        tap("القنوات ما تشتغل", 2); time.sleep(40)
        shot("a3_answer"); report("a3_answer")
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    sh("root"); time.sleep(4)
    sh("shell", "am", "start", "-n", PKG + "/com.mbm_soft.maxshowtv.ui.home.HomeActivity"); time.sleep(12)
    shot("h1_home"); report("h1_home")
    tap("لاحقاً", 3); shot("h1b_home")
    if tap("عكس الشاشة", 5): shot("h2_cast"); report("h2_cast")
    with open(os.path.join(OUT, "focus.txt"), "w") as f: f.write(sh("shell", "dumpsys", "activity", "activities")[:6000])
    sh("shell", "am", "force-stop", PKG); time.sleep(2)
    sh("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "aslive://open?t=matches", PKG)
    time.sleep(20)
    shot("m1_today"); report("m1_today")
    if tap("أمس", 20): shot("m2_yesterday"); report("m2_yesterday"); scroll_down(); shot("m3_yesterday_scrolled")
    if tap("باچر", 20): shot("m4_tomorrow"); report("m4_tomorrow")
    r = dump()
    cards = [n for n in nodes(r) if n.get("clickable") == "true" and n.get("class", "").endswith("LinearLayout")]
    if cards:
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", cards[0].get("bounds")))
        sh("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2)); time.sleep(3)
        shot("m5_actions"); report("m5_actions")
        if tap("ذكّرني", 3): shot("m6_after_bell"); report("m6_after_bell")
        p = find("فريقي المفضل")
        if p: sh("shell", "input", "tap", str(p[0]), str(p[1])); time.sleep(3)
        shot("m7_after_fav"); report("m7_after_fav")
    with open(os.path.join(OUT, "alarms.txt"), "w") as f: f.write(sh("shell", "dumpsys", "alarm")[:200000])
    with open(os.path.join(OUT, "crash.txt"), "w") as f: f.write(sh("logcat", "-d", "-b", "crash"))
try:
    main()
except Exception:
    traceback.print_exc()
