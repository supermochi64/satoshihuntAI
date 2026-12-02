"""Pick the compute device on the shared box: the GPU is also used by the owner's render / TTS jobs, so wait for free memory, then fall back to CPU threads."""
import os, subprocess, time


def free_mb():
    try: return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20).stdout.split()[0])
    except Exception: return 0


def pick(min_free=2500, wait=int(os.environ.get("GPU_WAIT", "900"))):
    t0 = time.time()
    while True:
        f = free_mb()
        if f >= min_free: print(f"device cuda ({f} MB free)", flush=True); return "cuda"
        if time.time() - t0 > wait: print(f"device cpu (GPU busy: {f} MB free after {wait}s)", flush=True); return "cpu"
        time.sleep(15)
