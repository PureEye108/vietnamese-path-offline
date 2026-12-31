"""Linux: plays a saved film and then the voices without internet, again and again. On 31 Dec 2026 the page stopped answering once at this place (Ubuntu 22.04, WebKitGTK 2.50.4) and once it did not. The loop showed why: the web process was gone, 12 of 15 times on Ubuntu 22.04, never on 24.04.
   python3 loop.py linux <output folder> <test program> [times]   ends with 1 when it stopped answering; then hang.txt holds what the web process was doing"""
import os, sys, time
N = int(sys.argv[4]) if len(sys.argv) > 4 else 15
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_test.py"), encoding="utf-8").read().split("\ntry:\n    if DESK: packed()")[0]; exec(compile(src, "app_test.py", "exec"))
start(); p = Page(); p.wait(READY, 90); note("loop: voices of the first level", p.wait(SAVED, 150)); save_film(p); net(False); bad = 0
for k in range(N):
    start(); p = Page(); p.wait(READY, 60); a = p.js(FILM, 40); p.js("location.hash='#/home'", 10); time.sleep(5); t = time.time(); v = p.js(SOUND % "s01", 60)
    note(f"loop {k + 1}", '"good":5' in str(v), f"{str(a)[:60]} | {str(v)[:50]} | {time.time() - t:.0f} s")
    if v is None:
        bad += 1; again = p.js("1", 10)
        with open(OUT + "/hang.txt", "a") as f:
            f.write(f"\n===== time {k + 1}, answers later: {again}\n" + sh("ps", "-eo", "pid,ppid,stat,pcpu,etime,comm", "--sort=-pcpu").stdout[:1500] + "\n")
            for i in sh("pgrep", "-f", "WebKitWebProcess").stdout.split(): f.write(f"--- {i}\n" + sh("sudo", "gdb", "-p", i, "-batch", "-ex", "set pagination off", "-ex", "thread apply all bt 25").stdout[-60000:])
net(True); sh("pkill", "-f", os.path.abspath(sys.argv[3])); print(bad, "times without an answer in", N); sys.exit(bad > 0)
