"""Exact circuit-level fault distance of a Stim circuit (undetectable logical errors).

Three exact methods on the full (hyperedge, never decomposed) detector
error model:

* ``stim_search``: stim's ``search_for_undetectable_logical_errors`` with all
  pruning disabled (exhaustive over detection-event sets, so exact; hyperedges kept).
* ``milp_distance``: an integer program over the DEM, solved with HiGHS
  (``scipy.optimize.milp``):  min sum x_e  s.t.  for every detector D:
  sum_{e: D in e} x_e = 2 y_D,  sum_{e: L0 in e} x_e = 2 y_L + 1,  x binary,
  y integer >= 0.  Optimal value = minimum number of DEM error mechanisms whose
  combined symptom is empty and which flip the observable.

``exact_distance`` (the default): the C++ exact search ``dem_mindist.cpp``.

DEM error mechanisms are counted with weight 1 each.  Stim merges circuit faults
with identical symptoms into one mechanism, so the DEM minimum equals the minimum
number of circuit fault locations (each single Pauli component of a channel is one
fault).
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import stim


def dem_of(circuit: stim.Circuit) -> stim.DetectorErrorModel:
    return circuit.detector_error_model(decompose_errors=False,
                                        approximate_disjoint_errors=True,
                                        flatten_loops=True)


def dem_mechanisms(dem: stim.DetectorErrorModel) -> list[tuple[frozenset[int], frozenset[int]]]:
    """List of (detectors, observables) per error mechanism (XOR-merged, deduplicated)."""
    out = set()
    for inst in dem.flattened():
        if inst.type != "error":
            continue
        dets, obs = set(), set()
        for t in inst.targets_copy():
            if t.is_relative_detector_id():
                dets ^= {t.val}
            elif t.is_logical_observable_id():
                obs ^= {t.val}
        if dets or obs:
            out.add((frozenset(dets), frozenset(obs)))
    return sorted(out, key=lambda x: (sorted(x[0]), sorted(x[1])))


@dataclass
class DistanceResult:
    distance: int
    seconds: float
    witness: list  # list of human readable fault descriptions
    method: str


def stim_search(circuit: stim.Circuit, limit: int = 100000) -> DistanceResult:
    t = time.time()
    errs = circuit.search_for_undetectable_logical_errors(
        dont_explore_detection_event_sets_with_size_above=limit,
        dont_explore_edges_with_degree_above=limit,
        dont_explore_edges_increasing_symptom_degree=False,
        canonicalize_circuit_errors=True,
    )
    wit = [describe_explained_error(e) for e in errs]
    return DistanceResult(len(errs), time.time() - t, wit, "stim_search")


def describe_explained_error(e: stim.ExplainedError) -> str:
    dets = [t.dem_target for t in e.dem_error_terms]
    loc = e.circuit_error_locations[0] if e.circuit_error_locations else None
    if loc is None:
        return f"{dets}"
    paulis = " ".join(f"{p.gate_target.pauli_type}{p.gate_target.value}"
                      for p in loc.flipped_pauli_product)
    fm = loc.flipped_measurement
    if fm is not None and getattr(fm, "record_index", None) is not None:
        paulis += f" meas-flip(rec {fm.record_index})"
    inst = loc.instruction_targets
    gate = inst.gate
    tg = [t.gate_target.value for t in inst.targets_in_range]
    return f"tick {loc.tick_offset}: {gate}{tg} -> {paulis}  symptoms {[str(x) for x in dets]}"


def milp_distance(circuit_or_dem, time_limit: float = 600.0, want_witness: bool = True,
                  observable: int = 0) -> DistanceResult:
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import lil_matrix

    t = time.time()
    dem = dem_of(circuit_or_dem) if isinstance(circuit_or_dem, stim.Circuit) else circuit_or_dem
    mechs = dem_mechanisms(dem)
    nd = dem.num_detectors
    m = len(mechs)
    # rows: detectors 0..nd-1, observable row nd
    rows_used = sorted({dd for dets, _ in mechs for dd in dets})
    ridx = {dd: i for i, dd in enumerate(rows_used)}
    R = len(rows_used) + 1
    A = lil_matrix((R, m + R), dtype=float)
    for j, (dets, obs) in enumerate(mechs):
        for dd in dets:
            A[ridx[dd], j] = 1
        if observable in obs:
            A[R - 1, j] = 1
    for i in range(R):
        A[i, m + i] = -2
    lb = np.zeros(R); ub = np.zeros(R)
    lb[R - 1] = ub[R - 1] = 1
    c = np.concatenate([np.ones(m), np.zeros(R)])
    integrality = np.ones(m + R)
    deg = np.asarray(A[:, :m].sum(axis=1)).ravel()
    hi = np.concatenate([np.ones(m), np.floor(deg / 2) + 1])
    res = milp(c, constraints=LinearConstraint(A.tocsr(), lb, ub), integrality=integrality,
               bounds=Bounds(np.zeros(m + R), hi),
               options={"time_limit": time_limit, "disp": False})
    if res.status != 0:
        raise RuntimeError(f"MILP not solved to optimality: {res.message}")
    x = np.round(res.x[:m]).astype(int)
    chosen = [mechs[j] for j in range(m) if x[j]]
    # verify witness
    acc = set(); o = 0
    for dets, obs in chosen:
        acc ^= set(dets); o ^= int(observable in obs)
    assert not acc and o == 1, "MILP witness does not verify"
    wit = []
    if want_witness and isinstance(circuit_or_dem, stim.Circuit):
        wit = explain_mechanisms(circuit_or_dem, chosen)
    return DistanceResult(int(x.sum()), time.time() - t, wit, "milp")


def explain_mechanisms(circuit: stim.Circuit, chosen) -> list[str]:
    out = []
    for dets, obs in chosen:
        filt = stim.DetectorErrorModel()
        targets = [stim.target_relative_detector_id(dd) for dd in sorted(dets)]
        targets += [stim.target_logical_observable_id(o) for o in sorted(obs)]
        filt.append("error", 0.001, targets)
        ex = circuit.explain_detector_error_model_errors(dem_filter=filt, reduce_to_one_representative_error=True)
        out.append(describe_explained_error(ex[0]) if ex else f"dets={sorted(dets)} obs={sorted(obs)}")
    return out


def circuit_distance(circuit: stim.Circuit, method: str = "milp", **kw) -> DistanceResult:
    if method == "exact":
        return exact_distance(circuit, **kw)
    if method == "milp":
        return milp_distance(circuit, **kw)
    if method == "stim":
        return stim_search(circuit, **kw)
    raise ValueError(method)


# --------------------------------------------------------------------------- C++ exact search
_HERE = __import__("pathlib").Path(__file__).resolve().parent
_SRC = _HERE / "dem_mindist.cpp"
_BIN = _HERE / "_build" / "dem_mindist"


def _ensure_binary() -> str:
    import subprocess
    if not _BIN.exists() or _BIN.stat().st_mtime < _SRC.stat().st_mtime:
        _BIN.parent.mkdir(exist_ok=True)
        tmp = _BIN.with_suffix(f".tmp{__import__('os').getpid()}")
        subprocess.run(["clang++", "-std=c++20", "-O3", str(_SRC), "-o", str(tmp)], check=True)
        tmp.replace(_BIN)
    return str(_BIN)


_CHILD = None  # the running solver process of this Python process (see kill_child)


def kill_child(*_args) -> None:
    """Kill the running solver, if any.  Installed as a SIGTERM handler in pool workers
    so that terminating a pool never leaves orphaned solver processes."""
    import os
    if _CHILD is not None and _CHILD.poll() is None:
        _CHILD.kill()
    os._exit(1)


def _run_solver(text: str, timeout: float | None) -> str:
    import subprocess
    global _CHILD
    _CHILD = subprocess.Popen([_ensure_binary()], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True)
    try:
        out, err = _CHILD.communicate(text, timeout=timeout)
    except subprocess.TimeoutExpired:
        _CHILD.kill()
        _CHILD.communicate()
        raise
    finally:
        rc, _CHILD = _CHILD.returncode, None
    if rc != 0:
        raise RuntimeError(f"dem_mindist failed ({rc}): {err.strip()}")
    return out


def exact_distance(circuit_or_dem, max_weight: int, want_witness: bool = True,
                   timeout: float | None = None, observable: int = 0) -> DistanceResult:
    """Exact min number of DEM mechanisms forming an undetectable error that flips
    logical observable ``observable``, searched up to ``max_weight``.  Returns
    distance = max_weight + 1 if none exists (i.e. the true distance is > max_weight)."""
    import subprocess
    t = time.time()
    is_circ = isinstance(circuit_or_dem, stim.Circuit)
    dem = dem_of(circuit_or_dem) if is_circ else circuit_or_dem
    mechs = dem_mechanisms(dem)
    lines = [f"{dem.num_detectors} {len(mechs)} {max_weight}"]
    for dets, obs in mechs:
        lines.append(f"{int(observable in obs)} {len(dets)} " + " ".join(map(str, sorted(dets))))
    out = _run_solver("\n".join(lines) + "\n", timeout).split("\n")
    if out[0].strip() == "none":
        return DistanceResult(max_weight + 1, time.time() - t, [], "dem_mindist")
    dist = int(out[0].split()[1])
    idx = [int(x) for x in out[1].split()[1:]]
    chosen = [mechs[i] for i in idx]
    acc, o = set(), 0
    for dets, obs in chosen:
        acc ^= set(dets); o ^= int(observable in obs)
    assert not acc and o == 1 and len(chosen) == dist == len(set(idx))
    wit = explain_mechanisms(circuit_or_dem, chosen) if (want_witness and is_circ) else []
    return DistanceResult(dist, time.time() - t, wit, "dem_mindist")


def exact_distances(circuit: stim.Circuit, max_weight: int, timeout: float | None = None
                    ) -> list[int]:
    """Exact distance (capped at max_weight + 1) for every logical observable of the
    circuit, sharing one DEM.  The circuit distance is the minimum of the list."""
    dem = dem_of(circuit)
    return [exact_distance(dem, max_weight, want_witness=False, timeout=timeout,
                           observable=k).distance
            for k in range(dem.num_observables)]
