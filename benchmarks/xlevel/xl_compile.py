# A rotation-key test program: one ciphertext rotated by the same amounts at several levels.
#   python xl_compile.py --name xl_a --top 24 --levels 24,20,14,8,3 --amounts 1,7,256,-3
# Every (level, amount) pair is a separate per-limb (rotate2) key in the package; with
# CERIUM_CROSS_LEVEL_KEYS=1 the runtime holds one key per amount at its highest level.
import argparse, json, os
from cerium.dsl import *
from cerium.compiler import cerium_compile

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True)
ap.add_argument("--top", type=int, default=24)
ap.add_argument("--levels", default="24,20,14,8,3")
ap.add_argument("--amounts", default="1,7,256,-3")
ap.add_argument("--vregs", type=int, default=2048)
ap.add_argument("--bits", type=int, default=56)
ap.add_argument("--bcus", type=int, default=64)
ap.add_argument("--prefix", default="outputs/")
a = ap.parse_args()
levels = sorted({int(x) for x in a.levels.split(",")}, reverse=True)
amounts = [int(x) for x in a.amounts.split(",")]
assert levels[0] <= a.top
outs = []
program = CeriumProgram(a.name, rns_bit_size=28, num_gpus=1)
with program:
    f = CeriumFunction(a.name, 1, 0)
    with f:
        x = CiphertextInput("x", a.bits, a.top)
        lvl = a.top
        for L in levels:
            while lvl > L:
                x = x.modswitch()
                lvl -= 1
            for k in amounts:
                n = f"z_{L}_{k}".replace("-", "m")
                Output(n, x.rotate2(k))
                outs.append({"name": n, "level": L, "amount": k})
os.environ["CERIUM_PRINT_GRAPHS"] = "0"
cerium_compile(program, a.top, 1, a.vregs, a.bcus, a.prefix)
json.dump({"top": a.top, "bits": a.bits, "levels": levels, "amounts": amounts, "outputs": outs},
          open(os.path.join(a.prefix, a.name, "xl.json"), "w"))
print("compiled", a.name, len(outs), "outputs")
