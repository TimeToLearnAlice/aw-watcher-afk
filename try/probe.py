"""Once a second: what each check of the branch says."""
import json, sys, time
MAC = sys.platform == "darwin"
if MAC:
    from aw_watcher_afk import macos as m
else:
    from aw_watcher_afk import windows as m
def ask(f):
    try: return f()
    except Exception as e: return repr(e)[:150]
while True:
    r = {"t": time.time(), "idle": ask(m.seconds_since_last_input), "locked": ask(m.is_screen_locked), "mic": ask(m.is_microphone_in_use)}
    if MAC:
        r["screen"] = ask(m.frontmost_app_keeps_display_awake); r["console"] = ask(m._on_console)
        r["front"] = ask(m._foreground_pid); T = ask(m._process_table); T = T if isinstance(T, dict) else {}
        n = lambda p: f"{T[p].name}({p}, child of {T[p].ppid})" if p in T else str(p)
        r["front"] = n(r["front"]); H = ask(m._assertions_by_pid)
        r["holders"] = [f"{n(p)}: {a.get('AssertType')} {str(a.get('AssertName'))[:60]} level={a.get('AssertLevel')} for={a.get('AssertionOnBehalfOfPID')}" for p, l in H.items() for a in l if "isplay" in str(a.get("AssertType")) or any(w in n(p) for w in ("afari", "WebKit", "hrome", "irefox", "plugin-container"))] if isinstance(H, dict) else H
    else:
        r["screen"] = ask(m.app_keeps_display_on)
    print(json.dumps(r, default=str), flush=True); time.sleep(1)
