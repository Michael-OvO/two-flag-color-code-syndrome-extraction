"""Time of one schedule at d = 9 on one thread, for 1,000 random schedules (writes logs/timing.json)."""
import json
import os
import random
import time

os.environ["OMP_NUM_THREADS"] = "1"
from common import physical_problem, plan_of  # noqa: E402
from cdist import kernel  # noqa: E402
from schedules import random_schedule  # noqa: E402

if __name__ == "__main__":
    rng = random.Random(9)
    todo = [random_schedule(rng) for _ in range(1000)]
    a = time.perf_counter()
    plans = [plan_of(physical_problem(9, *s)) for s in todo]
    b = time.perf_counter()
    for plan in plans:
        kernel.run_plan(plan)
    c = time.perf_counter()
    out = {"d": 9, "schedules": len(todo), "threads": 1, "prepare_ms": round(b - a, 3), "kernel_ms": round(c - b, 3),
           "total_ms": round(c - a, 3), "note": "milliseconds per schedule; preparation is Python"}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "timing.json")
    json.dump(out, open(path, "w"), indent=1)
    print(out)
