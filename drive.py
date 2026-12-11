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

def logs(name):
    pid = sh("shell","pidof",PKG).strip()
    if pid:
        with open(os.path.join(OUT,name+"_pid.txt"),"w") as f: f.write(sh("logcat","-d","-v","time","--pid",pid)[-60000:])
    lg = sh("logcat", "-d", "-v", "time")
    keep=[l for l in lg.splitlines() if any(k in l for k in ["kx_","AndroidRuntime","FATAL","com.kara","System.err"])]
    with open(os.path.join(OUT,name+".txt"),"w") as f: f.write("\n".join(keep[-400:]))

def probe():
    import urllib.request, urllib.parse, json
    KEY="Trfl~fF7dZHR3duej("
    URL="http://sukoluko.life:2082/iptv/V6APK/API-V6APK.php"
    x=lambda s:"".join(chr(ord(c)^ord(KEY[i%len(KEY)])) for i,c in enumerate(s))
    for mode,extra in [("active",{"code":"000000000000"}),("login",{"code":"00000000","user":"test","pass":"test"})]:
        req=dict(extra); req.update({"mac":"02:00:00:aa:bb:cc","sn":"02:00:00:aa:bb:cc","model":"generic","group":0,"token":"","mode":mode})
        body="json="+"".join(c if (c.isalnum() or c in "-_.~") else "%%%02X"%ord(c) for c in x(json.dumps(req,separators=(",",":"))))
        try:
            r=urllib.request.urlopen(urllib.request.Request(URL,data=body.encode("latin1"),headers={"Content-Type":"application/x-www-form-urlencoded","User-Agent":"okhttp/4.9.0"}),timeout=25)
            raw=r.read().decode("latin1")
            print("PROBE",mode,"http",r.status,"len",len(raw),"dec:",x(raw).strip()[:400])
        except Exception as e:
            print("PROBE",mode,"ERR",repr(e))

def to_login(limit=90):
    t0=time.time()
    while time.time()-t0<limit:
        r=dump()
        if find("كود التفعيل", r): return True
        p=find("دخول للتطبيق", r)
        if p: sh("shell","input","tap",str(p[0]),str(p[1])); time.sleep(3); continue
        time.sleep(3)
    return False

def submit_code():
    if not tap("كود التفعيل", 2, exact=True): print("no code cb"); return
    shot("b_checked"); report("b_checked")
    r=dump(); p = find("Active Code", r) or find("رمز التفعيل", r)
    print("code field:", p)
    if p:
        sh("shell","input","tap",str(p[0]),str(p[1])); time.sleep(1)
        sh("shell","input","text","000000000000"); time.sleep(1)
        sh("shell","input","keyevent","111"); time.sleep(1)
    r=dump(); p=find("ACTIVATE", r, exact=True) or find("تفعيل", r, exact=True)
    print("activate at:", p)
    if p: sh("shell","input","tap",str(p[0]),str(p[1]))
    time.sleep(1.5); shot("c_1s")
    for t in (5, 15, 30):
        time.sleep(5 if t==5 else (10 if t==15 else 15))
        shot("c_%ds"%t); report("c_%ds"%t)

def main():
    sh("uninstall", PKG)
    print(sh("install", "-r", "-g", "app.apk"))
    sh("shell", "logcat", "-c")
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    print("login reached:", to_login())
    shot("a_login"); report("a_login")
    submit_code()
    logs("log_code")
    sh("shell","logcat","-c")
    sh("shell","am","force-stop",PKG); time.sleep(2)
    sh("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    for t in (6, 15, 30):
        time.sleep(6 if t==6 else (9 if t==15 else 15))
        shot("d_relaunch_%ds"%t); report("d_relaunch_%ds"%t)
    print("login reached after relaunch:", to_login(60))
    shot("d_login2"); report("d_login2")
    logs("log_relaunch")

try:
    main()
except Exception:
    traceback.print_exc()
# rt2 1796672446
# r1797003284

# r1797003621

# r1797004086

# r1797014372

# r1797014828

# r1797015302

# r1797016392
