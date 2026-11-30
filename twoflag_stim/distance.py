"""Exact circuit-level fault distance of a Stim circuit.

The fault distance is the minimum number of error mechanisms of the circuit's detector
error model (DEM) whose combined symptom is empty and which flip a logical observable.
The DEM is the full hypergraph (``decompose_errors=False``) and every mechanism counts
with weight 1.  Stim merges circuit faults with identical symptoms into one mechanism,
so this minimum equals the minimum number of circuit fault locations (each single Pauli
component of a noise channel is one fault).

Solvers
    ``exact_distance`` / ``exact_distances``
        The C++ search ``dem_mindist.cpp``.  Every distance this package reports comes
        from it; the header of the C++ file proves that the search is exact.
    ``milp_distance``
        Reference solver: an integer program over the DEM, solved by HiGHS.
    ``stim_search``
        Reference solver: Stim's ``search_for_undetectable_logical_errors``, which is a
        heuristic in general and is used here only with every truncation disabled.
The two reference solvers exist to cross-check ``exact_distance`` (``solver_check.py``
and the tests).
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import stim

# The stored results (results/) were produced with this Stim version.  The DEM of a
# circuit is computed by Stim, so results from another version need the same checks again.
STIM_VERSION_OF_RESULTS = "1.16.0"

Mechanism = tuple[frozenset[int], frozenset[int]]  # (detectors, observables)


# --------------------------------------------------------------------------- DEM
def dem_of(circuit: stim.Circuit) -> stim.DetectorErrorModel:
    """The hypergraph DEM of a circuit.  ``approximate_disjoint_errors`` only affects
    probabilities (it lets Stim accept PAULI_CHANNEL_2), not which mechanisms exist."""
    return circuit.detector_error_model(decompose_errors=False,
                                        approximate_disjoint_errors=True,
                                        flatten_loops=True)


def dem_mechanisms(dem: stim.DetectorErrorModel) -> list[Mechanism]:
    """Distinct error mechanisms of a DEM as (detectors, observables), sorted.

    Targets repeated inside one ``error`` instruction cancel, so an instruction with
    ``^`` separators is the XOR of its parts.  Three kinds of instruction contribute
    nothing to a minimum-weight logical error and are dropped:

    * probability 0: the error cannot occur.  This matches Stim, whose circuit-to-DEM
      conversion never emits such an instruction and whose searches skip it;
    * no detector and no observable: the error has no effect;
    * a repetition of an earlier mechanism: two identical mechanisms cancel, so a
      minimum-weight logical error never contains both.
    """
    mechanisms = set()
    for instruction in dem.flattened():
        if instruction.type != "error" or instruction.args_copy()[0] == 0:
            continue
        detectors, observables = set(), set()
        for target in instruction.targets_copy():
            if target.is_relative_detector_id():
                detectors ^= {target.val}
            elif target.is_logical_observable_id():
                observables ^= {target.val}
        if detectors or observables:
            mechanisms.add((frozenset(detectors), frozenset(observables)))
    return sorted(mechanisms, key=lambda mechanism: (sorted(mechanism[0]), sorted(mechanism[1])))


def _check_is_logical(chosen: Sequence[Mechanism], observable: int, solver: str) -> None:
    """Raise unless ``chosen`` has an empty combined symptom and flips ``observable``."""
    symptom, flipped = set(), 0
    for detectors, observables in chosen:
        symptom ^= set(detectors)
        flipped ^= int(observable in observables)
    if symptom or flipped != 1:
        raise RuntimeError(f"{solver} witness does not verify")


@dataclass
class DistanceResult:
    distance: int
    seconds: float
    witness: list[str]  # one human-readable fault description per mechanism
    method: str


# --------------------------------------------------------------------------- witnesses
_ANY_NONZERO_PROBABILITY = 0.001  # explain_detector_error_model_errors only matches the targets


def describe_explained_error(error: stim.ExplainedError) -> str:
    """One line: where a circuit fault with this symptom happens and what it flips."""
    symptom = [term.dem_target for term in error.dem_error_terms]
    if not error.circuit_error_locations:
        return f"{symptom}"
    location = error.circuit_error_locations[0]
    paulis = " ".join(f"{p.gate_target.pauli_type}{p.gate_target.value}"
                      for p in location.flipped_pauli_product)
    flipped_measurement = location.flipped_measurement
    if flipped_measurement is not None and getattr(flipped_measurement, "record_index", None) is not None:
        paulis += f" meas-flip(rec {flipped_measurement.record_index})"
    instruction = location.instruction_targets
    targets = [t.gate_target.value for t in instruction.targets_in_range]
    return (f"tick {location.tick_offset}: {instruction.gate}{targets} -> {paulis}"
            f"  symptoms {[str(x) for x in symptom]}")


def explain_mechanisms(circuit: stim.Circuit, chosen: Iterable[Mechanism]) -> list[str]:
    """A circuit fault (one representative) for each of the given DEM mechanisms."""
    descriptions = []
    for detectors, observables in chosen:
        dem_filter = stim.DetectorErrorModel()
        targets = [stim.target_relative_detector_id(d) for d in sorted(detectors)]
        targets += [stim.target_logical_observable_id(o) for o in sorted(observables)]
        dem_filter.append("error", _ANY_NONZERO_PROBABILITY, targets)
        explained = circuit.explain_detector_error_model_errors(
            dem_filter=dem_filter, reduce_to_one_representative_error=True)
        descriptions.append(describe_explained_error(explained[0]) if explained
                            else f"dets={sorted(detectors)} obs={sorted(observables)}")
    return descriptions


# --------------------------------------------------------------------------- C++ exact search
SOURCE = Path(__file__).resolve().parent / "dem_mindist.cpp"
BINARY = SOURCE.parent / "build" / "dem_mindist"
COMPILE_FLAGS = ("-std=c++20", "-O3")


def compiler() -> str:
    """The C++ compiler: ``$CXX`` if it is set, else clang++; g++ if that one is not found.

    The same rule as ``twoflag.cppcore.compiler`` and ``certify.run_certification.compiler``;
    the packages do not import one another, so each has its own copy."""
    found = shutil.which(os.environ.get("CXX", "clang++")) or shutil.which("g++")
    if found is None:
        raise RuntimeError("no C++ compiler found (set CXX)")
    return found


def compile_solver(binary: Path, extra_flags: Sequence[str] = ()) -> None:
    """Compile ``dem_mindist.cpp`` with :func:`compiler`.

    The compiler writes a temporary file that is then renamed onto ``binary``, so a
    concurrent caller never runs a half-written binary.
    """
    binary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=binary.name + ".", suffix=".tmp", dir=binary.parent)
    os.close(fd)
    try:
        subprocess.run([compiler(), *COMPILE_FLAGS, *extra_flags, "-o", tmp, str(SOURCE)], check=True)
        os.replace(tmp, binary)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def ensure_built() -> Path:
    """Compile the solver if the binary is missing or older than the source."""
    if not BINARY.exists() or BINARY.stat().st_mtime < SOURCE.stat().st_mtime:
        compile_solver(BINARY)
    return BINARY


def solver_input(num_detectors: int, rows: Iterable[tuple[int, Sequence[int]]], max_weight: int) -> str:
    """Input text of dem_mindist; ``rows`` holds (observable bit, detectors) per mechanism."""
    rows = list(rows)
    lines = [f"{num_detectors} {len(rows)} {max_weight}"]
    lines += [f"{bit} {len(detectors)} " + " ".join(map(str, detectors)) for bit, detectors in rows]
    return "\n".join(lines) + "\n"


_running_solver: subprocess.Popen | None = None  # the solver process of this Python process


def run_solver(input_text: str, timeout: float | None = None, binary: Path | None = None
               ) -> tuple[int | None, list[int]]:
    """Run dem_mindist.  Returns (minimum weight, witness mechanism indices), or
    (None, []) if no logical error of weight <= max_weight exists."""
    global _running_solver
    _running_solver = subprocess.Popen([str(binary or ensure_built())], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        stdout, stderr = _running_solver.communicate(input_text, timeout=timeout)
    except subprocess.TimeoutExpired:
        _running_solver.kill()
        _running_solver.communicate()
        raise
    finally:
        return_code, _running_solver = _running_solver.returncode, None
    if return_code != 0:
        raise RuntimeError(f"dem_mindist failed ({return_code}): {stderr.strip()}")
    lines = stdout.split("\n")
    if lines[0].strip() == "none":
        return None, []
    return int(lines[0].split()[1]), [int(x) for x in lines[1].split()[1:]]


def _kill_solver_and_exit(*_signal_args) -> None:
    if _running_solver is not None and _running_solver.poll() is None:
        _running_solver.kill()
    os._exit(1)


def kill_solver_on_sigterm() -> None:
    """Pool-worker initializer: a worker that is terminated kills its running solver
    first, so terminating a pool never leaves orphaned solver processes."""
    signal.signal(signal.SIGTERM, _kill_solver_and_exit)


def exact_distance(circuit_or_dem, max_weight: int, want_witness: bool = True,
                   timeout: float | None = None, observable: int = 0) -> DistanceResult:
    """Exact minimum number of DEM mechanisms forming an undetectable error that flips
    logical observable ``observable``, searched up to ``max_weight``.  Returns
    distance = max_weight + 1 if none exists (i.e. the true distance is > max_weight)."""
    start = time.time()
    is_circuit = isinstance(circuit_or_dem, stim.Circuit)
    dem = dem_of(circuit_or_dem) if is_circuit else circuit_or_dem
    mechanisms = dem_mechanisms(dem)
    rows = [(int(observable in observables), sorted(detectors)) for detectors, observables in mechanisms]
    distance, indices = run_solver(solver_input(dem.num_detectors, rows, max_weight), timeout)
    if distance is None:
        return DistanceResult(max_weight + 1, time.time() - start, [], "dem_mindist")
    chosen = [mechanisms[i] for i in indices]
    _check_is_logical(chosen, observable, "dem_mindist")
    if not len(chosen) == distance == len(set(indices)):
        raise RuntimeError("dem_mindist witness does not have the reported weight")
    witness = explain_mechanisms(circuit_or_dem, chosen) if (want_witness and is_circuit) else []
    return DistanceResult(distance, time.time() - start, witness, "dem_mindist")


def exact_distances(circuit: stim.Circuit, max_weight: int, timeout: float | None = None
                    ) -> list[int]:
    """Exact distance (capped at max_weight + 1) for every logical observable of the
    circuit, sharing one DEM.  The circuit distance is the minimum of the list."""
    dem = dem_of(circuit)
    return [exact_distance(dem, max_weight, want_witness=False, timeout=timeout,
                           observable=k).distance
            for k in range(dem.num_observables)]


# --------------------------------------------------------------------------- reference: MILP
def milp_distance(circuit_or_dem, time_limit: float = 600.0, want_witness: bool = True,
                  observable: int = 0) -> DistanceResult:
    """Reference solver: the minimum-weight logical error as an integer program (HiGHS).

    Binary x_e per mechanism, integer y >= 0 per constraint row:
        minimize sum_e x_e
        for every detector D:   sum_{e containing D} x_e = 2 y_D
        for the observable:     sum_{e flipping it} x_e = 2 y_L + 1
    Raises RuntimeError if HiGHS does not prove optimality (time limit, or no logical
    error exists).
    """
    # Imported here: only this reference solver needs scipy, and the import would cost
    # every campaign worker process about 0.4 s.
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import lil_matrix

    start = time.time()
    is_circuit = isinstance(circuit_or_dem, stim.Circuit)
    dem = dem_of(circuit_or_dem) if is_circuit else circuit_or_dem
    mechanisms = dem_mechanisms(dem)
    n_mechanisms = len(mechanisms)
    used_detectors = sorted({d for detectors, _ in mechanisms for d in detectors})
    row_of_detector = {d: i for i, d in enumerate(used_detectors)}
    n_rows = len(used_detectors) + 1
    observable_row = n_rows - 1
    # columns: x_e for the mechanisms, then y for the rows
    parity = lil_matrix((n_rows, n_mechanisms + n_rows), dtype=float)
    for e, (detectors, observables) in enumerate(mechanisms):
        for d in detectors:
            parity[row_of_detector[d], e] = 1
        if observable in observables:
            parity[observable_row, e] = 1
    for row in range(n_rows):
        parity[row, n_mechanisms + row] = -2
    right_hand_side = np.zeros(n_rows)
    right_hand_side[observable_row] = 1
    cost = np.concatenate([np.ones(n_mechanisms), np.zeros(n_rows)])
    row_degree = np.asarray(parity[:, :n_mechanisms].sum(axis=1)).ravel()
    upper = np.concatenate([np.ones(n_mechanisms), np.floor(row_degree / 2) + 1])
    solution = milp(cost, constraints=LinearConstraint(parity.tocsr(), right_hand_side, right_hand_side),
                    integrality=np.ones(n_mechanisms + n_rows),
                    bounds=Bounds(np.zeros(n_mechanisms + n_rows), upper),
                    options={"time_limit": time_limit, "disp": False})
    if solution.status != 0:
        raise RuntimeError(f"MILP not solved to optimality: {solution.message}")
    selected = np.round(solution.x[:n_mechanisms]).astype(int)
    chosen = [mechanisms[e] for e in range(n_mechanisms) if selected[e]]
    _check_is_logical(chosen, observable, "MILP")
    witness = explain_mechanisms(circuit_or_dem, chosen) if (want_witness and is_circuit) else []
    return DistanceResult(int(selected.sum()), time.time() - start, witness, "milp")


# --------------------------------------------------------------------------- reference: Stim
# Above the number of detectors of every circuit this package builds, so neither size
# limit of Stim's search can truncate it (stim_search checks this).
_NO_SIZE_LIMIT = 100_000


def stim_search(circuit: stim.Circuit) -> DistanceResult:
    """Reference solver: Stim's ``search_for_undetectable_logical_errors``, untruncated.

    Stim documents this function as a heuristic without guarantees: its
    ``dont_explore_*`` arguments truncate the search, and a truncated search can miss
    the shortest error, so its result is then only an upper bound on the distance.
    Here both size limits exceed the number of detectors and the degree-increase cut is
    off, so nothing is truncated.  Even so, the function is used only to cross-check
    ``exact_distance`` with an independent implementation; no reported distance comes
    from it.  It needs far more time and memory than dem_mindist (about 16 GB for a
    combined D5 circuit).
    """
    if circuit.num_detectors >= _NO_SIZE_LIMIT:
        raise ValueError("circuit too large for an untruncated Stim search")
    start = time.time()
    errors = circuit.search_for_undetectable_logical_errors(
        dont_explore_detection_event_sets_with_size_above=_NO_SIZE_LIMIT,
        dont_explore_edges_with_degree_above=_NO_SIZE_LIMIT,
        dont_explore_edges_increasing_symptom_degree=False,
        canonicalize_circuit_errors=True,
    )
    witness = [describe_explained_error(error) for error in errors]
    return DistanceResult(len(errors), time.time() - start, witness, "stim_search")
