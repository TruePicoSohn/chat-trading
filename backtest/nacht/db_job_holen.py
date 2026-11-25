# Wartet auf einen Databento-Batchauftrag (eine Datei), laedt ihn herunter und wandelt ihn mit db_minuten.py um. Schluessel nur aus DBK.
# Aufruf: DBK=... python3 nacht/db_job_holen.py JOB_ID NAME
import os, sys, time, glob, subprocess, databento as db
job, name = sys.argv[1], sys.argv[2]; c = db.Historical(os.environ["DBK"]); ziel = f"daten/databento/job_{name}"
while True:
    j = [x for x in c.batch.list_jobs(states=["queued", "processing", "done"], since="2026-11-24") if x["id"] == job]
    if j and j[0]["state"] == "done": break
    print(time.strftime("%H:%M:%S"), job, j[0]["state"] if j else "?", flush=True); time.sleep(60)
for v in range(4):
    try: c.batch.download(job_id=job, output_dir=ziel); break
    except Exception as e: print("Download-Fehler", str(e)[:150], flush=True); time.sleep(20)
f = [p for p in glob.glob(f"{ziel}/**/*.dbn.zst", recursive=True)][0]; print("geladen", f, os.path.getsize(f) / 1e6, "MB", flush=True)
r = subprocess.run(["python3", "nacht/db_minuten.py", f, name], capture_output=True, text=True); print(r.stdout[-1500:], r.stderr[-500:], flush=True)
repo = "/home/user/btc"
for cmd in (["git", "add", f"databento/{name}_1m"], ["git", "commit", "-q", "-m", f"{name}-Minutenkerzen (Databento ohlcv-1m)"]):
    subprocess.run(cmd, cwd=repo)
for v in range(4):
    p = subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=repo, capture_output=True, text=True)
    if p.returncode == 0: break
    time.sleep(2 ** (v + 1))
print("gepusht", p.returncode, flush=True)
