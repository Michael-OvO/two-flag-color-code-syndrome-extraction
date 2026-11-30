"""Savings profiles s_d(E; b) = d - eta_d(E; b) of every block of D_d, d = 5..dmax; exact oriented types."""
import sys, json, hashlib, pickle
import numpy as np
from family import get
from decode import block_profile

dmax = int(sys.argv[1]) if len(sys.argv) > 1 else 13
types = {}   # profile bytes -> type id
rep = {}
table = {}
for d in range(5, dmax + 1, 2):
    C = get(d)
    row = {}
    for pos, t in sorted(C.block_pos.items(), key=lambda kv: (-(kv[0][0] + kv[0][1]), -kv[0][0])):
        s = (d - block_profile(C, t)).astype(np.int8)
        key = s.tobytes()
        if key not in types:
            types[key] = len(types)
            rep[types[key]] = (d, pos)
        row[pos] = types[key]
        table[(d, pos)] = s
    print(f"d={d}:", "  ".join(f"{pos}:T{ty}" for pos, ty in row.items()))
print("distinct savings profiles:", len(types))
for key, ty in types.items():
    s = np.frombuffer(key, dtype=np.int8)
    hist = {int(v): int((s == v).sum()) for v in sorted(set(s.tolist()))}
    print(f"  T{ty}: first seen at d={rep[ty][0]} block {rep[ty][1]}; savings histogram {hist}; sha1 {hashlib.sha1(key).hexdigest()[:12]}")
pickle.dump({"table": table, "types": {v: np.frombuffer(k, dtype=np.int8) for k, v in types.items()}}, open(f"profiles_{dmax}.pkl", "wb"))
