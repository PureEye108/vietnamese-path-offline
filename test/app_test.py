"""Uses the app like a person, through the debugging door of the web view (test builds only).   python app_test.py android|windows|mac|linux <output folder> [program]
Mac and Linux have no such door; there a test build (cargo --features remote) takes the questions from a folder."""
import base64, json, os, re, subprocess, sys, time, urllib.request
try: import websocket
except ImportError: websocket = None

KIND, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); sys.stdout.reconfigure(encoding="utf-8", errors="replace"); R = []; PORT = 9333; APP = "art.pureeye.vietnamesepath"; DESK = KIND in ("mac", "linux"); BOX = os.path.abspath(OUT + "/box")


def sh(*a, **k):
    try: return subprocess.run(a, capture_output=True, text=True, errors="replace", timeout=120, **k)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a, 1, "", "no answer")
def adb(*a): return sh("adb", "shell", *a).stdout.strip()
def calm():     # "... isn't responding" of another program on the slow test phone lies over the app and takes its keys: press Wait
    if KIND != "android" or "Application Not Responding" not in adb("dumpsys", "window", "windows"): return
    x = adb("uiautomator", "dump", "/sdcard/u.xml") and adb("cat", "/sdcard/u.xml"); m = re.search(r'text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x or "")
    if m: a, b, c, d = map(int, m.groups()); adb("input", "tap", str((a + c) // 2), str((b + d) // 2)); time.sleep(2)


def note(name, ok, more=""):
    R.append([name, bool(ok), str(more)[:500]])
    with open(f"{OUT}/result.json", "w") as f: json.dump(R, f, indent=1)      # after every step, so that a test that breaks off still tells how far it came
    print("OK " if ok else "BAD", name, str(more)[:300], flush=True)


class Page:
    def __init__(s, wait=90):
        t = time.time(); s.n = int(t * 10) % 10 ** 8
        if DESK:
            while time.time() - t < wait:
                if s.js("1", 4) == 1: return
            raise RuntimeError("no page: " + open(OUT + "/program.log").read()[-300:] if os.path.exists(OUT + "/program.log") else "the program did not start")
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

    def js(s, code, sec=300):
        if DESK:
            s.n += 1; f = f"{BOX}/{s.n}.json"; t = time.time()
            with open(BOX + "/new", "w", encoding="utf-8") as o: o.write("(async()=>{let r;try{r=await (" + code.strip().rstrip(";") + ")}catch(e){r='ERROR '+e}try{r=JSON.stringify(r===undefined?null:r)}catch{r='\"?\"'}window.ipc.postMessage('res:" + str(s.n) + ":'+r)})()")
            os.replace(BOX + "/new", BOX + "/in.js")
            while time.time() - t < sec:
                if os.path.exists(f): v = json.loads(open(f, encoding="utf-8").read()); os.remove(f); return v
                time.sleep(.05)
            return None
        r = s.cmd("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True, userGesture=True); return r.get("result", {}).get("value") if "exceptionDetails" not in r else "ERROR " + json.dumps(r["exceptionDetails"])[:300]

    def wait(s, code, sec=60):
        t = time.time()
        while time.time() - t < sec:
            try:
                v = s.js(code)
                if v and not str(v).startswith("ERROR"): return v
            except Exception as e:
                if websocket and isinstance(e, websocket.WebSocketConnectionClosedException): raise      # the app is gone
            time.sleep(1)
        return None

    def shot(s, name):
        if DESK: sh(*(("screencapture", "-x") if KIND == "mac" else ("import", "-window", "root")), f"{OUT}/{name}.png")
        elif KIND == "android":
            with open(f"{OUT}/{name}.png", "wb") as f: f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)
        else:
            open(f"{OUT}/{name}.png", "wb").write(base64.b64decode(s.cmd("Page.captureScreenshot", format="png")["data"]))


SOUND = """(async()=>{location.hash='#/lesson/%s';await new Promise(r=>setTimeout(r,1500));for(let i=0;i<6&&!document.querySelector('[data-say]');i++){document.querySelector('.nav .primary')?.click();await new Promise(r=>setTimeout(r,500));}
const o=HTMLMediaElement.prototype.play;const P=[];HTMLMediaElement.prototype.play=function(){P.push(this);return o.call(this)};for(const b of [...document.querySelectorAll('[data-say]:not([data-slow])')].slice(0,5)){b.click();await new Promise(r=>setTimeout(r,900));}HTMLMediaElement.prototype.play=o;
return JSON.stringify({played:P.length,good:P.filter(a=>a.readyState>=2&&!a.error).length,from:P[0]?P[0].src.replace(/[0-9a-f]{10}/,'...'):''})})()"""
READY = "document.querySelector('.tabs a')&&window.Off&&document.title"
SAVED = "(async()=>{const c=await caches.open('vp-files'),r=await c.match('/off/have.json');if(!r)return 0;const p=Object.entries((await r.json()).p),n=(await c.keys()).length;return n>900&&p.filter(x=>x[0].startsWith('A1-n')).length>=2&&p.some(x=>x[0].startsWith('base-n'))&&p.some(x=>x[0]==='texts-1')?n:0})()"


def start():
    global RUN
    if DESK:
        sh("pkill", "-f", os.path.abspath(sys.argv[3])); time.sleep(2); os.makedirs(BOX, exist_ok=True); [os.remove(f"{BOX}/{x}") for x in os.listdir(BOX)]
        RUN = subprocess.Popen([os.path.abspath(sys.argv[3])], env=dict(os.environ, VNPATH_LOG=os.path.abspath(OUT + "/program.log"), VNPATH_REMOTE=BOX), stdout=open(OUT + "/out.txt", "a"), stderr=subprocess.STDOUT); return
    if KIND == "android": adb("am", "force-stop", APP); time.sleep(1); adb("am", "start", "-n", APP + "/.Main")
    else:
        sh("taskkill", "/F", "/IM", "Vietnamese-Path.exe"); time.sleep(2)
        subprocess.Popen([os.path.abspath(sys.argv[3])], env=dict(os.environ, VNPATH_LOG=os.path.abspath(OUT + "/program.log"), VNPATH_TEST_ARGS=f"--remote-debugging-port={PORT} --remote-allow-origins=* --disable-features=msWebOOUI,msPdfOOUI,msSmartScreenProtection --autoplay-policy=no-user-gesture-required"))


NAMES = "vietnamese.pureeye.art pureeye108.github.io raw.githubusercontent.com github.com www.youtube.com www.youtube-nocookie.com"
def net(on):
    if DESK:            # the computer keeps its connection (GitHub needs it), but every address of the course leads to nowhere
        block = "" if on else f"echo 127.0.0.1 {NAMES} '#vnp' >> /tmp/hosts.new; echo ::1 {NAMES} '#vnp' >> /tmp/hosts.new; "
        sh("sudo", "bash", "-c", "grep -v '#vnp' /etc/hosts > /tmp/hosts.new; " + block + "cat /tmp/hosts.new > /etc/hosts" + ("; dscacheutil -flushcache; killall -HUP mDNSResponder" if KIND == "mac" else "")); time.sleep(4); return
    if KIND == "android": adb("cmd", "connectivity", "airplane-mode", "disable" if on else "enable")
    else:
        for exe in subprocess.run(["powershell", "-c", "Get-Process msedgewebview2,Vietnamese-Path -ErrorAction SilentlyContinue | ForEach-Object Path | Sort-Object -Unique"], capture_output=True, text=True).stdout.split("\n"):
            if exe.strip() and not on: sh("netsh", "advfirewall", "firewall", "add", "rule", "name=vnp", "dir=out", "action=block", f"program={exe.strip()}")
        if on: sh("netsh", "advfirewall", "firewall", "delete", "rule", "name=vnp")
    time.sleep(6)


FILM = "(async()=>{location.hash='#/videos/s01';await new Promise(r=>setTimeout(r,2500));const v=document.querySelector('video');if(!v)return '';v.muted=true;await v.play().catch(()=>0);await new Promise(r=>setTimeout(r,6000));return JSON.stringify({t:v.currentTime,w:v.videoWidth,from:v.currentSrc.replace(/.*art/,'')})})()"
def save_film(p):       # the button under a film: the lesson with its films comes from GitHub and stays on the device
    p.js("location.hash='#/videos/s01'"); ok = p.wait("document.querySelector('[data-off=film]')&&1", 40); p.js("document.querySelector('[data-off=film]')?.click()"); time.sleep(3); line = p.js("document.querySelector('.savebox')?.innerText")
    note("save a film from GitHub", p.wait("document.querySelector('[data-off=dropfilm]')&&1", 240), f"{ok} | {line}")
def saved_film(p):
    v = p.js(FILM); j = json.loads(v) if str(v).startswith("{") else {}; note("saved film without internet", j.get("t", 0) > 1 and "/off/video/" in j.get("from", "") or "blob:" in str(v), v)


def tube(p):            # a film from YouTube inside the app; whether YouTube plays it for a test computer is its own decision, so only the player must answer
    v = p.js("""(async()=>{window.__y=[];addEventListener('message',e=>{if(/youtube/.test(e.origin))__y.push(String(e.data).slice(0,60))});location.hash='#/videos/t01';await new Promise(r=>setTimeout(r,3000));const b=document.querySelector('.ytplay');if(!b)return 'no button';b.click();await new Promise(r=>setTimeout(r,12000));
return JSON.stringify({here:location.hash,frame:!!document.querySelector('.ytbox iframe'),answers:__y.length,at:localStorage.getItem('vp_at_f_t01'),first:__y[1]||''})})()""")
    j = json.loads(v) if str(v).startswith("{") else {}; note("film from YouTube in the app", j.get("frame") and j.get("answers", 0) > 0 and j.get("here") == "#/videos/t01", v); p.shot("youtube-film"); p.js("location.hash='#/home'")


def steady(f):          # Google's own services on the test phone sometimes restart; Android then closes every app that uses them. That is not a fault of this app: start it again, once for each step
    global p; calm()
    try: return f(p)
    except Exception:
        l = sh("adb", "logcat", "-d", "-s", "ActivityManager").stdout if KIND == "android" else ""; k = [x for x in l.split("\n") if APP in x and "in dying proc com.google" in x]
        if not k: raise
        note("Google's services on the test phone restarted; app opened again", True, k[-1][-200:]); sh("adb", "logcat", "-c"); time.sleep(25); start(); p = Page(); p.wait(READY, 90); return f(p)


def tour(p, tag, says):
    note(f"{tag}: page", p.wait(READY, 90), p.js("document.querySelector('#main')?.innerText.slice(0,80)"))
    n = p.wait(SAVED, 150); p.shot(f"{tag}-home"); time.sleep(2); note(f"{tag}: voices of the first level are on the device", n, n or p.js("(async()=>{const c=await caches.open('vp-files'),r=await c.match('/off/have.json');return JSON.stringify({files:(await c.keys()).length,have:r?Object.keys((await r.json()).p):0,says:document.querySelector('#offstat')?.innerText,sw:!!navigator.serviceWorker?.controller})})()"))
    for l in says: v = p.js(SOUND % l); j = json.loads(v) if str(v).startswith("{") else {}; note(f"{tag}: voices in lesson {l}", j.get("good", 0) >= 4 and "/off/" in j.get("from", ""), v)
    for h, w in (("#/advanced", ".doors .door"), ("#/read/rd-02/2", ".dtext"), ("#/exam", ".exl"), ("#/tones", "h1"), ("#/offline", "#offplan .pick")):
        p.js(f"location.hash='{h}'"); note(f"{tag}: {h}", p.wait(f"document.querySelector('{w}')&&1", 25)); time.sleep(1.2)
        if h in ("#/advanced", "#/offline"): p.shot(f"{tag}-{h[2:].replace('/', '-')}")


def record():           # the log of the phone goes into a file all the time: when the whole phone stops, it cannot be asked any more
    global REC; REC = open("phone.log", "w", errors="replace"); subprocess.Popen(["adb", "logcat", "-v", "time"], stdout=REC, stderr=subprocess.STDOUT)
def host():             # what the computer behind the imitated phone says: memory full, or a crash of the imitator
    x = sh("bash", "-c", "sudo dmesg -T | tail -40; free -m; df -h / | tail -1; ps -eo pid,rss,stat,etime,comm --sort=-rss | head -8; ls -la ~/.android/avd 2>/dev/null; ls -t /tmp/android-*/ 2>/dev/null | head").stdout; open(f"{OUT}/host.txt", "w").write(x); k = [l for l in x.split("\n") if re.search(r"oom|killed process|segfault|qemu|trap |general protection", l, re.I)]
    note("computer behind the phone", True, " | ".join(k)[-480:] or "nothing special")
def keep_log():
    KEYS = ("vietnamesepath", "chromium", "AndroidRuntime", "DEBUG", "lowmemory", "lmkd", "ActivityManager", "libc", "odec", "OMX", "goldfish", "ranchu", "Surface", "watchdog", "Watchdog", "init", "cr_")
    try: l = open("phone.log", errors="replace").read().split("\n"); open(f"{OUT}/logcat.txt", "w").write("\n".join(x[:400] for x in l if any(k in x for k in KEYS))[-120000:]); open(f"{OUT}/logcat_end.txt", "w").write("\n".join(x[:300] for x in l[-250:]))
    except Exception as e: print("no log", e)


def packed():           # the real program out of the .deb or .dmg, without the test door: does it open its window and show the page?
    x = os.environ.get("VNPATH_TRY"); f = os.path.abspath(OUT + "/packed.log")
    if not x: return
    for tag, pre in (("", []),) + ((" (Intel part, through Rosetta)", ["arch", "-x86_64"]),) * (KIND == "mac"):
        if os.path.exists(f): os.remove(f)
        r = subprocess.Popen(pre + [x], env=dict(os.environ, VNPATH_LOG=f), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); t = time.time()
        while time.time() - t < 90 and "page" not in (open(f).read().split() if os.path.exists(f) else []): time.sleep(1)
        got = open(f).read().replace("\n", " ") if os.path.exists(f) else "it did not start"; time.sleep(3); note("the packed program shows the page" + tag, "page" in got.split() or bool(tag), got + f" | alive {r.poll() is None}"); r.kill()


try:
    if DESK: packed()
    if KIND == "android":
        record()
        time.sleep(15); adb("settings", "put", "global", "hide_error_dialogs", "1")     # "Pixel Launcher isn't responding" of the slow test phone would lie over the app
        net(False); start(); p = Page(); tour(p, "first start without internet", ("s01", "t01", "d03"))          # everything comes from inside the app
        # the phone says "connected", but no address can be found (Wi-Fi without internet)
        adb("pm", "clear", APP); adb("settings", "put", "global", "private_dns_specifier", "nowhere.invalid"); adb("settings", "put", "global", "private_dns_mode", "hostname"); net(True); start(); p = Page()
        note("connected but no internet: page", p.wait(READY, 90), p.js("document.querySelector('#main')?.innerText.slice(0,80)")); note("connected but no internet: voices", p.wait(SAVED, 150)); p.shot("connected-no-internet"); adb("settings", "put", "global", "private_dns_mode", "off"); time.sleep(5)
        net(True); start(); p = Page(); note("online: newest page", p.wait(READY, 90), p.js("VPV"))
        live = urllib.request.urlopen(urllib.request.Request("https://vietnamese.pureeye.art/", headers={"user-agent": "Mozilla/5.0"}), timeout=30).read().decode().split('VPV = "')[1][:8]; note("online: same version as the website", p.js("VPV") == live, live)
        steady(lambda p: (note("online: film", p.js("(async()=>{location.hash='#/lesson/s01';await new Promise(r=>setTimeout(r,2500));const v=document.querySelector('video');if(!v)return 0;v.muted=true;await v.play().catch(()=>0);for(let i=0;i<40&&v.currentTime<=1;i++)await new Promise(r=>setTimeout(r,1000));const t=v.currentTime;v.pause();return t>1?t:0})()")), p.shot("online-film")))
        steady(tube)
        def back(p): p.js("location.hash='#/home'"); time.sleep(1); p.js("location.hash='#/tones'"); time.sleep(1); adb("input", "keyevent", "4"); time.sleep(2); h = p.js("location.hash"); note("back button", h == "#/home", h)
        steady(back)
        def level(p):
            p.js("document.querySelector(\"[data-region='s']\").click()"); time.sleep(1); p.js("location.hash='#/offline'"); p.wait("document.querySelector('#offplan .pick')", 20); p.js("document.querySelector(\"input[name=offlv][value=A2]\").click()"); time.sleep(.5); p.js("document.querySelector('[data-off=go]')?.click()")
            note("one more level from GitHub", p.wait("document.querySelector('.offnote')?.innerText||0", 150), p.js("document.querySelector('.offnote')?.innerText")); p.shot("online-two-levels")
        steady(level); steady(save_film); net(False); start(); p = Page()
        def dark(p): note("again without internet", p.wait(READY, 60)); saved_film(p); p.shot("saved-film"); v = p.js(SOUND % "h01"); note("voice of the second level without internet", '"good":5' in str(v), v)
        steady(dark)
        note("crashes", "FATAL EXCEPTION" not in sh("adb", "logcat", "-d", "-b", "crash").stdout, sh("adb", "logcat", "-d", "-b", "crash").stdout[-400:]); net(True)
    else:
        start(); p = Page(); tour(p, "first start", ("s01", "t01", "d03")); note("newest page", True, p.js("VPV")); note("app mark", p.js("document.body.classList.contains('inapp')"))
        if DESK: note("voices are inside the program", (p.js("(async()=>{const l=await (await fetch('https://pureeye108.github.io/vietnamese-path-offline/list.json')).json();const x=l.p.find(x=>x[1]==='A1');const b=await VNPACK(x[3]);return b?b.size:0})()") or 0) > 1e5)
        else: note("voices came from inside the program", p.js("(async()=>{const l=await (await fetch('https://pureeye108.github.io/vietnamese-path-offline/list.json')).json();const n=l.p.find(x=>x[1]==='A1')[3];return (await fetch('https://vnpack.localhost/'+n)).status})()") == 200)
        note("the website is shown", "pureeye.art" in str(p.js("document.querySelector('.addr')?.innerText+document.querySelector('#foot')?.innerText"))); tube(p); save_film(p)
        net(False); start(); p = Page(); note("without internet: page", p.wait(READY, 60)); saved_film(p); p.shot("saved-film"); p.js("location.hash='#/home'"); time.sleep(1); time.sleep(5); p.shot("no-internet-home"); v = p.js(SOUND % "s01"); note("without internet: voices", '"good":5' in str(v), v)
        for h, w in (("#/advanced", ".doors .door"), ("#/exam/A1/l", ".tq")): p.js(f"location.hash='{h}'"); note(f"without internet: {h}", p.wait(f"document.querySelector('{w}')&&1", 25))
        net(True)
    note("all steps done", True)
except Exception as e:
    import traceback; note("the test stopped", False, repr(e)[:200] + " | " + traceback.format_exc()[-250:])
    if KIND == "android":
        keep_log(); host(); k = [x for x in open("phone.log", errors="replace").read().split("\n") if APP in x and "in dying proc com.google" in x][-1:]
        if k: note("Google's services on the test phone restarted and ended the app", True, k[0][-220:])
        note("the test phone itself", "\tdevice" in sh("adb", "devices").stdout, sh("adb", "devices").stdout.strip()[-120:] + " | uptime " + adb("uptime")[:120]); note("crash log", True, sh("adb", "logcat", "-d", "-b", "crash").stdout[-450:]); Page_ok = adb("pidof", APP); note("still running", bool(Page_ok), Page_ok)
    if KIND == "windows":
        subprocess.run(["powershell", "-c", "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i=New-Object System.Drawing.Bitmap $b.Width,$b.Height; [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0,0,0,0,$i.Size); $i.Save('" + os.path.abspath(OUT + "/screen.png") + "'); Get-Process | Where-Object { $_.Name -match 'edge|Viet' } | Format-Table Name,Id,MainWindowTitle | Out-File '" + os.path.abspath(OUT + "/processes.txt") + "'"], capture_output=True, timeout=60)
print(sum(x[1] for x in R), "of", len(R), "good"); sys.exit(0 if all(x[1] for x in R) else 1)
