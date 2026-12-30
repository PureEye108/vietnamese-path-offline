"""Uses the app like a person, through the debugging door of the web view (test builds only).   python app_test.py android|windows <output folder>"""
import base64, json, os, subprocess, sys, time, urllib.request
import websocket

KIND, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); R = []; PORT = 9333; APP = "art.pureeye.vietnamesepath"


def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, errors="replace", timeout=120, **k)
def adb(*a): return sh("adb", "shell", *a).stdout.strip()


def note(name, ok, more=""): R.append([name, bool(ok), str(more)[:500]]); print("OK " if ok else "BAD", name, str(more)[:300], flush=True)


class Page:
    def __init__(s, wait=90):
        t = time.time(); s.n = 0
        while True:
            try:
                if KIND == "android":
                    pid = adb("pidof", APP); sh("adb", "forward", f"tcp:{PORT}", f"localabstract:webview_devtools_remote_{pid}")
                l = [x for x in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=5).read()) if x["type"] == "page"]
                s.w = websocket.create_connection(l[0]["webSocketDebuggerUrl"], timeout=60, suppress_origin=True); return
            except Exception as e:
                if time.time() - t > wait: raise RuntimeError(f"no page: {e}")
                time.sleep(2)

    def cmd(s, m, **p):
        s.n += 1; s.w.send(json.dumps({"id": s.n, "method": m, "params": p}))
        while True:
            j = json.loads(s.w.recv())
            if j.get("id") == s.n: return j.get("result", j)

    def js(s, code):
        r = s.cmd("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True, userGesture=True); return r.get("result", {}).get("value") if "exceptionDetails" not in r else "ERROR " + json.dumps(r["exceptionDetails"])[:300]

    def wait(s, code, sec=60):
        t = time.time()
        while time.time() - t < sec:
            try:
                v = s.js(code)
                if v and not str(v).startswith("ERROR"): return v
            except Exception: pass
            time.sleep(1)
        return None

    def shot(s, name):
        if KIND == "android":
            with open(f"{OUT}/{name}.png", "wb") as f: f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)
        else:
            open(f"{OUT}/{name}.png", "wb").write(base64.b64decode(s.cmd("Page.captureScreenshot", format="png")["data"]))


SOUND = """(async()=>{location.hash='#/lesson/%s';await new Promise(r=>setTimeout(r,1500));for(let i=0;i<6&&!document.querySelector('[data-say]');i++){document.querySelector('.nav .primary')?.click();await new Promise(r=>setTimeout(r,500));}
const o=HTMLMediaElement.prototype.play;const P=[];HTMLMediaElement.prototype.play=function(){P.push(this);return o.call(this)};for(const b of [...document.querySelectorAll('[data-say]:not([data-slow])')].slice(0,5)){b.click();await new Promise(r=>setTimeout(r,900));}HTMLMediaElement.prototype.play=o;
return JSON.stringify({played:P.length,good:P.filter(a=>a.readyState>=2&&!a.error).length,from:P[0]?P[0].src.replace(/[0-9a-f]{10}/,'...'):''})})()"""
READY = "document.querySelector('.tabs a')&&window.Off&&document.title"
SAVED = "(async()=>{const c=await caches.open('vp-files'),r=await c.match('/off/have.json');if(!r)return 0;const p=Object.entries((await r.json()).p),n=(await c.keys()).length;return n>900&&p.filter(x=>x[0].startsWith('A1-n')).length>=2&&p.some(x=>x[0].startsWith('base-n'))&&p.some(x=>x[0]==='texts-1')?n:0})()"


def start():
    if KIND == "android": adb("am", "force-stop", APP); time.sleep(1); adb("am", "start", "-n", APP + "/.Main")
    else:
        sh("taskkill", "/F", "/IM", "Vietnamese-Path.exe"); time.sleep(2)
        subprocess.Popen([os.path.abspath(sys.argv[3])], env=dict(os.environ, VNPATH_LOG=os.path.abspath(OUT + "/program.log"), VNPATH_TEST_ARGS=f"--remote-debugging-port={PORT} --remote-allow-origins=* --disable-features=msWebOOUI,msPdfOOUI,msSmartScreenProtection --autoplay-policy=no-user-gesture-required"))


def net(on):
    if KIND == "android": adb("cmd", "connectivity", "airplane-mode", "disable" if on else "enable")
    else:
        for exe in subprocess.run(["powershell", "-c", "Get-Process msedgewebview2,Vietnamese-Path -ErrorAction SilentlyContinue | ForEach-Object Path | Sort-Object -Unique"], capture_output=True, text=True).stdout.split("\n"):
            if exe.strip() and not on: sh("netsh", "advfirewall", "firewall", "add", "rule", "name=vnp", "dir=out", "action=block", f"program={exe.strip()}")
        if on: sh("netsh", "advfirewall", "firewall", "delete", "rule", "name=vnp")
    time.sleep(6)


def tour(p, tag, says):
    note(f"{tag}: page", p.wait(READY, 90), p.js("document.querySelector('#main')?.innerText.slice(0,80)"))
    n = p.wait(SAVED, 150); p.shot(f"{tag}-home"); time.sleep(2); note(f"{tag}: voices of the first level are on the device", n, n)
    for l in says: v = p.js(SOUND % l); j = json.loads(v) if str(v).startswith("{") else {}; note(f"{tag}: voices in lesson {l}", j.get("good", 0) >= 4 and "/off/" in j.get("from", ""), v)
    for h, w in (("#/advanced", ".doors .door"), ("#/read/rd-02/2", ".dtext"), ("#/exam", ".exl"), ("#/tones", "h1"), ("#/offline", "#offplan .pick")):
        p.js(f"location.hash='{h}'"); note(f"{tag}: {h}", p.wait(f"document.querySelector('{w}')&&1", 25)); time.sleep(1.2)
        if h in ("#/advanced", "#/offline"): p.shot(f"{tag}-{h[2:].replace('/', '-')}")


try:
    if KIND == "android":
        net(False); start(); p = Page(); tour(p, "first start without internet", ("s01", "t01", "d03"))          # everything comes from inside the app
        # the phone says "connected", but no address can be found (Wi-Fi without internet)
        adb("pm", "clear", APP); adb("settings", "put", "global", "private_dns_specifier", "nowhere.invalid"); adb("settings", "put", "global", "private_dns_mode", "hostname"); net(True); start(); p = Page()
        note("connected but no internet: page", p.wait(READY, 90), p.js("document.querySelector('#main')?.innerText.slice(0,80)")); note("connected but no internet: voices", p.wait(SAVED, 150)); p.shot("connected-no-internet"); adb("settings", "put", "global", "private_dns_mode", "off"); time.sleep(5)
        net(True); start(); p = Page(); note("online: newest page", p.wait(READY, 90), p.js("VPV"))
        live = urllib.request.urlopen(urllib.request.Request("https://vietnamese.pureeye.art/", headers={"user-agent": "Mozilla/5.0"}), timeout=30).read().decode().split('VPV = "')[1][:8]; note("online: same version as the website", p.js("VPV") == live, live)
        note("online: film", p.js("(async()=>{location.hash='#/lesson/s01';await new Promise(r=>setTimeout(r,2500));const v=document.querySelector('video');if(!v)return 0;v.muted=true;await v.play().catch(()=>0);await new Promise(r=>setTimeout(r,6000));return v.currentTime>1?v.currentTime:0})()")); p.shot("online-film")
        p.js("location.hash='#/home'"); time.sleep(1); p.js("location.hash='#/tones'"); time.sleep(1); adb("input", "keyevent", "4"); time.sleep(2); note("back button", p.js("location.hash") == "#/home", p.js("location.hash"))
        p.js("document.querySelector(\"[data-region='s']\").click()"); time.sleep(1); p.js("location.hash='#/offline'"); p.wait("document.querySelector('#offplan .pick')", 20); p.js("document.querySelector(\"input[name=offlv][value=A2]\").click()"); time.sleep(.5); p.js("document.querySelector('[data-off=go]')?.click()")
        note("one more level from GitHub", p.wait("document.querySelector('.offnote')?.innerText||0", 150), p.js("document.querySelector('.offnote')?.innerText")); p.shot("online-two-levels")
        net(False); start(); p = Page(); note("again without internet", p.wait(READY, 60)); v = p.js(SOUND % "h01"); note("voice of the second level without internet", '"good":5' in str(v), v)
        note("crashes", "FATAL EXCEPTION" not in sh("adb", "logcat", "-d", "-b", "crash").stdout, sh("adb", "logcat", "-d", "-b", "crash").stdout[-400:]); net(True)
    else:
        start(); p = Page(); tour(p, "first start", ("s01", "t01", "d03")); note("newest page", True, p.js("VPV")); note("app mark", p.js("document.body.classList.contains('inapp')"))
        note("voices came from inside the program", p.js("(async()=>{const l=await (await fetch('https://pureeye108.github.io/vietnamese-path-offline/list.json')).json();const n=l.p.find(x=>x[1]==='A1')[3];return (await fetch('https://vnpack.localhost/'+n)).status})()"))
        net(False); start(); p = Page(); note("without internet: page", p.wait(READY, 60)); time.sleep(5); p.shot("no-internet-home"); v = p.js(SOUND % "s01"); note("without internet: voices", '"good":5' in str(v), v)
        for h, w in (("#/advanced", ".doors .door"), ("#/exam/A1/l", ".tq")): p.js(f"location.hash='{h}'"); note(f"without internet: {h}", p.wait(f"document.querySelector('{w}')&&1", 25))
        net(True)
except Exception as e:
    note("the test stopped", False, repr(e))
    if KIND == "android":
        l = sh("adb", "logcat", "-d", "-t", "4000").stdout; open(f"{OUT}/logcat.txt", "w").write("\n".join(x for x in l.split("\n") if any(k in x for k in ("vietnamesepath", "chromium", "AndroidRuntime", "DEBUG", "lowmemory", "ActivityManager", "libc")))[-60000:]); note("crash log", True, sh("adb", "logcat", "-d", "-b", "crash").stdout[-450:]); Page_ok = adb("pidof", APP); note("still running", bool(Page_ok), Page_ok)
    if KIND == "windows":
        subprocess.run(["powershell", "-c", "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i=New-Object System.Drawing.Bitmap $b.Width,$b.Height; [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0,0,0,0,$i.Size); $i.Save('" + os.path.abspath(OUT + "/screen.png") + "'); Get-Process | Where-Object { $_.Name -match 'edge|Viet' } | Format-Table Name,Id,MainWindowTitle | Out-File '" + os.path.abspath(OUT + "/processes.txt") + "'"], capture_output=True, timeout=60)
json.dump(R, open(f"{OUT}/result.json", "w"), indent=1); print(sum(x[1] for x in R), "of", len(R), "good"); sys.exit(0 if all(x[1] for x in R) else 1)
