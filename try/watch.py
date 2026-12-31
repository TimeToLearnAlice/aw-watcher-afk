"""The real watcher loop with a stand-in for the server: prints what it would send."""
import sys, time, types
from unittest.mock import MagicMock
from aw_watcher_afk import afk
afk.ActivityWatchClient = MagicMock()
w = afk.AFKWatcher(types.SimpleNamespace(host=None, port=None, timeout=8.0, poll_time=1.0, detect_media=sys.argv[1] == "on"), testing=True)
last = None
def ping(is_afk, timestamp, duration=0):
    global last
    if is_afk != last:
        last = is_afk
        print(f"{time.time():.1f} {'away' if is_afk else 'present'} from {timestamp.timestamp():.1f}", flush=True)
w.ping = ping
w.heartbeat_loop()
