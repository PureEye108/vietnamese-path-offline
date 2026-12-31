"""Decides about the Android app from the results of all imitated phones.   python3 verdict.py <folder>   prints success or failure, writes verdict.txt and copies the best result to "best"
pass    = every step good, up to "all steps done"
gone    = the imitated phone itself disappeared (adb knows no device any more), or its Google services restarted and Android ended every app that used them, and every step before that was good: says nothing about the app
fault   = anything else, also a crash of the app on a phone that still answers
success = at least one pass and no fault"""
import json, shutil, sys
from pathlib import Path
G = Path(sys.argv[1]); out = []
for d in sorted(G.glob("test-android-*")):
    try: R = json.loads((d / "result.json").read_text())
    except (OSError, ValueError): out.append((d, "gone", 0, "no result: the phone did not start")); continue
    bad = [r for r in R if not r[1]]; done = any(r[0] == "all steps done" for r in R); n = sum(1 for r in R if r[1]); stop = next((i for i, r in enumerate(R) if r[0] == "the test stopped"), None)
    lost = any(r[0] == "the test phone itself" and not r[1] or r[0].startswith("Google's services on the test phone restarted and ended") for r in R)
    k = "pass" if done and not bad else "gone" if lost and stop is not None and all(r[1] for r in R[:stop]) else "fault"
    out.append((d, k, n, "; ".join(f"{r[0]}: {r[2][:140]}" for r in bad)))
order = {"pass": 0, "fault": 1, "gone": 2}; best = sorted(out, key=lambda x: (order[x[1]], -x[2]))
if best: shutil.copytree(best[0][0], G / "best", dirs_exist_ok=True)
ks = [x[1] for x in out]; v = "success" if "pass" in ks and "fault" not in ks else "failure"
(G / "verdict.txt").write_text(v + "\n" + "\n".join(f"{d.name}: {k}, {n} good; {m}" for d, k, n, m in out) + "\n"); print(v)
