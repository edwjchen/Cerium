# Run a compiled xlevel program: keys, one run, decrypt every output and compare to np.roll.
#   python xl_run.py --name xl_a [--base outputs/compiled]
# CERIUM_CROSS_LEVEL_KEYS=1 in the environment switches the runtime to cross-level keys.
import argparse, json, os, random, re, sys, time, subprocess, threading
import numpy as np
from primes import Primes
import cerium.runtime as cerium_runtime

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True)
ap.add_argument("--base", default="outputs/compiled")
ap.add_argument("--json", default=None)
ap.add_argument("--label", default="")
a = ap.parse_args()
os.environ.setdefault("CERIUM_RUNTIME_NUM_ITERS", "5")
SLOTS = 1 << 15
random.seed(10); np.random.seed(10)

def secret_key(slots, hw):
    sk = [0] * (2 * slots); c = 0
    while c < hw:
        p = random.randint(0, 2 * slots - 1)
        if sk[p]: continue
        sk[p] = 1 if random.randint(0, 1) else -1; c += 1
    return sk

def gpu_used():
    try:
        import ctypes
        free = ctypes.c_size_t(); total = ctypes.c_size_t()
        lib = ctypes.CDLL("libcudart.so")
        lib.cudaMemGetInfo(ctypes.byref(free), ctypes.byref(total))
        return (total.value - free.value) / 2**20
    except Exception:
        return None

fdir = os.path.join(a.base, a.name)
meta = json.load(open(os.path.join(fdir, "xl.json")))
sk = secret_key(SLOTS, SLOTS); ek = secret_key(SLOTS, 32)
seed = np.random.randint(0, 2**32 - 1, size=8).tolist()
ctx = cerium_runtime.Context(SLOTS, Primes)
enc_ctx = cerium_runtime.CKKSEncryptorContext(ctx, sk, ek, seed)
encryptor = cerium_runtime.CKKSEncryptor(enc_ctx, seed)
io_gen = cerium_runtime.IOGenerator(ctx)
t0 = time.time()
io_gen.generate_and_serialize_evalkeys(f"{fdir}/evalkeys", f"{fdir}/program_inputs", enc_ctx)
t_keys = time.time() - t0
raw_w = cerium_runtime.RawInputsWrapper({})
io_gen.generate_and_serialize_plaintexts(f"{fdir}/plaintexts", f"{fdir}/program_inputs", raw_w)
base_mib = gpu_used()
program = cerium_runtime.FusedKernelProgram(ctx, a.base, a.name)
fmap = program.make_program(1, {a.name: {"use_cudagraph": "False"}}, raw_w)
fn = fmap[a.name]
scale = Primes[meta["top"] - 1] * (Primes[meta["top"] - 2] if meta.get("bits", 28) == 56 else 1)
xv = np.random.uniform(-1, 1, SLOTS)
enc_in = io_gen.generate_ciphertext_inputs(f"{fdir}/program_inputs",
                                           cerium_runtime.RawInputsWrapper({"x": (xv.astype(np.complex128), scale)}), enc_ctx)
fn.copy_ciphertext_inputs_to_gpu(f"{fdir}/inputs", 1, enc_in)
loaded_mib = gpu_used()
import tempfile
tf = tempfile.TemporaryFile(); saved = os.dup(1); sys.stdout.flush(); os.dup2(tf.fileno(), 1)
try:
    program.run()
    outs = fn.get_program_outputs()
finally:
    sys.stdout.flush(); os.dup2(saved, 1)
tf.seek(0); log = tf.read().decode(errors="replace"); tf.close()
m = re.findall(r"Average Execution Time = ([0-9.]+) milliseconds", log)
errs = {}
for o in meta["outputs"]:
    z = np.real(np.array(encryptor.decrypt_and_decode(outs[o["name"]], scale)))
    ref = np.roll(xv, -o["amount"])
    d = np.abs(z - ref)
    errs[o["name"]] = {"path": o.get("path"), "level": o["level"], "k": o["amount"],
        "max": float(d.max()), "median": float(np.median(d)), "p999": float(np.quantile(d, 0.999)),
        "n_gt_1e-3": int((d > 1e-3).sum()), "worst_slots": np.argsort(d)[-5:][::-1].tolist(),
        "max_vs_identity": float(np.abs(z - xv).max())}
res = {"name": a.name, "label": a.label, "cross_level": os.environ.get("CERIUM_CROSS_LEVEL_KEYS", "0"),
       "latency_ms": float(m[-1]) if m else None, "t_keys_s": round(t_keys, 2),
       "gpu_mib_before_load": base_mib, "gpu_mib_loaded": loaded_mib,
       "dnum_loc": meta.get("dnum_loc"), "errs": errs}
print("RESULT", json.dumps(res))
if a.json:
    open(a.json, "a").write(json.dumps(res) + "\n")
