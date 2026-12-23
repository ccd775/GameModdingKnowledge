# Client for CcStudioCtl (runs on the machine with CharaStudio).
# usage: python st.py <request.txt> [timeout_s] [--studio-dir DIR]   -> queues it, waits for the response, prints it
# DIR = <game>/UserData/ccstudio: --studio-dir, else KK_STUDIO_DIR, else <KK_GAME_DIR>/UserData/ccstudio
import argparse, os, shutil, sys, time
ap = argparse.ArgumentParser(description="Queue a CcStudioCtl request file and print the response.")
ap.add_argument("request")
ap.add_argument("timeout", nargs="?", type=float, default=120)
ap.add_argument("--studio-dir", default=os.environ.get("KK_STUDIO_DIR") or (
    os.path.join(os.environ["KK_GAME_DIR"], "UserData", "ccstudio") if os.environ.get("KK_GAME_DIR") else None))
args = ap.parse_args()
if not args.studio_dir:
    ap.error("set KK_STUDIO_DIR (<game>/UserData/ccstudio) or KK_GAME_DIR, or pass --studio-dir")
G = args.studio_dir
src = args.request
timeout = args.timeout
rid = time.strftime("%Y%m%d-%H%M%S-") + os.path.splitext(os.path.basename(src))[0]
req = os.path.join(G, "req", rid + ".txt")
res = os.path.join(G, "res", rid + ".txt")
os.makedirs(os.path.dirname(req), exist_ok=True)
shutil.copyfile(src, req + ".tmp")
os.replace(req + ".tmp", req)
t0 = time.time()
while time.time() - t0 < timeout:
    if os.path.exists(res):
        time.sleep(0.1)
        print(open(res, encoding="utf-8").read(), end="")
        sys.exit(0)
    time.sleep(0.3)
print(f"TIMEOUT after {timeout}s (request {rid} still queued or running)")
sys.exit(2)
