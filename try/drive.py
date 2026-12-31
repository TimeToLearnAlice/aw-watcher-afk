"""Real browsers play a video on GitHub's macOS and Windows machines, nobody touches the computer."""
import glob, http.server, json, os, platform, shutil, subprocess as S, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.path.join(ROOT, "try-out"); os.makedirs(OUT, exist_ok=True)
MAC = sys.platform == "darwin"
if sys.platform.startswith("linux"): sys.exit(0)
want, said = "nothing", []
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=HERE)
    def do_GET(s):
        if s.path != "/want": return super().do_GET()
        b = want.encode(); s.send_response(200); s.send_header("Cache-Control", "no-store"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        said.append(s.rfile.read(int(s.headers["Content-Length"])).decode()); s.send_response(204); s.end_headers()
    def log_message(s, *a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8123), Q).serve_forever, daemon=True).start()
U = "http://localhost:8123/p.html"
env = dict(os.environ, PYTHONPATH=ROOT, PYTHONUNBUFFERED="1")
def sh(*c): return S.run(c, stdout=S.PIPE, stderr=S.STDOUT, timeout=60).stdout.decode(errors="replace").strip()
def shot(n):
    p = os.path.join(OUT, n + ".png")
    try:
        if MAC: sh("screencapture", "-x", p)
        else: sh("powershell", "-Command", f"Add-Type -A System.Windows.Forms,System.Drawing;$b=[Windows.Forms.Screen]::PrimaryScreen.Bounds;$i=New-Object Drawing.Bitmap $b.Width,$b.Height;[Drawing.Graphics]::FromImage($i).CopyFromScreen(0,0,0,0,$i.Size);$i.Save('{p}')")
    except Exception as e: print("no picture:", e)
FF = {"media.autoplay.default": 0, "media.autoplay.blocking_policy": 0, "media.navigator.streams.fake": "true", "media.navigator.permission.disabled": "true", "browser.aboutwelcome.enabled": "false", "datareporting.policy.dataSubmissionEnabled": "false", "browser.shell.checkDefaultBrowser": "false", "termsofuse.bypassNotification": "true"}
CH = ["--no-first-run", "--no-default-browser-check", "--autoplay-policy=no-user-gesture-required", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
def start(b):
    d = tempfile.mkdtemp()
    if b == "Firefox":
        open(d + "/user.js", "w").write("".join(f'user_pref("{k}",{v});\n' for k, v in FF.items())); a = ["-no-remote", "-profile", d, U]
    elif b == "Safari": a = []
    else: a = CH + ["--user-data-dir=" + d, U]
    if MAC:  # the first start of a browser can keep `open` waiting for minutes; the page says when it is there
        S.Popen(["open", "-a", "Safari", U] if b == "Safari" else ["open", "-na", b, "--args", *a]); return
    x = {"Firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe", "Google Chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe", "Microsoft Edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"}[b]
    S.Popen([x, *a])
def front(b):
    if MAC:
        try: sh("open", "-a", b)
        except S.TimeoutExpired: print("  could not bring the browser to the front", flush=True)
def stop(b):
    if MAC: sh("pkill", "-x", b if b != "Firefox" else "firefox")
    else: sh("taskkill", "/F", "/T", "/IM", {"Firefox": "firefox.exe", "Google Chrome": "chrome.exe", "Microsoft Edge": "msedge.exe"}[b])
def run(script, name, *a):
    f = open(os.path.join(OUT, name), "w"); return S.Popen([sys.executable, os.path.join(HERE, script), *a], env=env, stdout=f, stderr=S.STDOUT)
def lines(name): return open(os.path.join(OUT, name), errors="replace").read().splitlines()
print("machine:", platform.platform(), platform.mac_ver()[0])
only = open(os.path.join(HERE, "only")).read().split(",")
for b in [x.strip() for x in only if MAC]:
    k = b.split()[-1].lower(); want = "nothing"; said.clear(); print(f"\n===== {b}", flush=True); start(b)
    t = time.time()
    while not said and time.time() - t < 300: time.sleep(0.5)
    print("page:", said, flush=True); time.sleep(4); p = run("probe.py", k + "-probe.txt"); time.sleep(3); marks = []
    for ph in ["nothing", "video", "pause", "muted", "pause", "picture", "music", "call", "video+other app in front", "pause"]:
        want = ph.split("+")[0]; n = len(said); front(b); time.sleep(1.5)
        if "+" in ph: sh("open", "-a", "TextEdit") if MAC else S.Popen(["notepad.exe"])
        a = time.time() + 1.5; time.sleep(8); marks.append((ph, a, time.time(), said[n:]))
        if ph in ("video", "call", "video+other app in front"): shot(k + "-" + want + ("-behind" if "+" in ph else ""))
        if "+" in ph: (sh("pkill", "-x", "TextEdit"), sh("open", "-a", b)) if MAC else sh("taskkill", "/F", "/IM", "notepad.exe")
    p.kill(); p.wait(); R = []
    for l in lines(k + "-probe.txt"):
        try: R.append(json.loads(l))
        except ValueError: print("  probe:", l[:200])
    for ph, a, z, sd in marks:
        s = [r for r in R if a <= r["t"] <= z]; x = s[-1] if s else {}
        print(f"  {ph:26} screen {sum(r['screen'] is True for r in s)}/{len(s)}  mic {sum(r['mic'] is True for r in s)}/{len(s)}  idle={x.get('idle')} locked={x.get('locked')} console={x.get('console')} front={x.get('front')} err={[r[q] for r in s[-1:] for q in ('screen', 'mic') if not isinstance(r[q], bool)]}\n      page: {sd}\n      holders: {x.get('holders')}", flush=True)
    # The whole watcher, AFK after 8 seconds, with the switch and without
    want = "pause"; time.sleep(12); W = [run("watch.py", f"{k}-watch-{o}.txt", o) for o in ("on", "off")]; time.sleep(6); front(b); time.sleep(6); T = []
    for ph, d in (("video", 25), ("pause", 18), ("video", 12), ("pause", 14)): want = ph; T.append((time.time(), ph)); time.sleep(d)
    for w in W: w.kill(); w.wait()
    z = T[0][0]; print("  whole watcher, seconds from the first play:", [(round(t - z, 1), ph) for t, ph in T])
    for o in ("on", "off"):
        print(f"   switch {o}:")
        for l in lines(f"{k}-watch-{o}.txt"):
            q = l.split()
            try: print(f"     at {float(q[0]) - z:6.1f} {q[1]} from {float(q[3]) - z:6.1f}")
            except (ValueError, IndexError): print("     ", l[:200])
    sys.stdout.flush(); stop(b); time.sleep(4)
