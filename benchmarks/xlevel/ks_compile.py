# Coarse-vs-fine key-switch probe (from xl_compile.py): at each level, rotate by each amount with the coarse
# path (x << k, broadcast digits; CERIUM_KS_DNUM_LOC=d forces d digits) and the per-limb path (rotate2).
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
ap.add_argument("--paths", default="fine,coarse")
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
                for path in a.paths.split(","):
                    n = f"{path}_{L}_{k}"
                    Output(n, x.rotate2(k) if path == "fine" else (x << k))
                    outs.append({"name": n, "level": L, "amount": k, "path": path})
os.environ["CERIUM_PRINT_GRAPHS"] = "0"
cerium_compile(program, a.top, 1, a.vregs, a.bcus, a.prefix)
json.dump({"top": a.top, "bits": a.bits, "dnum_loc": os.environ.get("CERIUM_KS_DNUM_LOC", "table"), "levels": levels, "amounts": amounts, "outputs": outs},
          open(os.path.join(a.prefix, a.name, "xl.json"), "w"))
print("compiled", a.name, len(outs), "outputs")
