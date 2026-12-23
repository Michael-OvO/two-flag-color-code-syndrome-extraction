import sys, subprocess, time
from mycode import build, write
ORD = {"A": lambda p: (p[1] - p[0], -(p[0] + p[1])),     # referee sweep: along hypotenuse, opposite direction to the repo
       "R": lambda p: (-(p[0] + p[1]), -p[0])}            # anti-diagonal rows (wide)
d = int(sys.argv[1]); o = sys.argv[2] if len(sys.argv) > 2 else "A"; npat = sys.argv[3] if len(sys.argv) > 3 else "256"
C = build(d); write(C, f"code_{d}_{o}.txt", ORD[o])
t = time.time()
print(subprocess.run(["./prof", f"code_{d}_{o}.txt", f"tab_{d}_{o}.txt", "4", npat], capture_output=True, text=True), time.time() - t)
