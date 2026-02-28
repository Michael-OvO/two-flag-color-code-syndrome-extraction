from pathlib import Path
import importlib.util
import re

def _load_get_config():
    repo_root = Path(__file__).resolve().parents[2]
    code_config_path = repo_root / "stim_analysis" / "config_search" / "code_config.py"
    spec = importlib.util.spec_from_file_location(
        "code_config_for_sync_test", code_config_path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.get_config


def _extract_struct_block(src: str, struct_name: str) -> str:
    match = re.search(
        rf"struct\s+{struct_name}\s*\{{(.*?)\n\s*\}};",
        src,
        re.DOTALL,
    )
    assert match is not None, f"Could not find struct {struct_name} in C++ source"
    return match.group(1)


def _extract_int(block: str, symbol: str) -> int:
    match = re.search(rf"static constexpr int {symbol}\s*=\s*([^;]+);", block)
    assert match is not None, f"Could not find symbol {symbol}"
    return _eval_expr(block, match.group(1).strip(), {})


def _resolve_symbol(block: str, symbol: str, cache: dict) -> int:
    if symbol in cache:
        return cache[symbol]
    match = re.search(rf"static constexpr int {symbol}\s*=\s*([^;]+);", block)
    assert match is not None, f"Could not resolve symbol {symbol}"
    value = _eval_expr(block, match.group(1).strip(), cache)
    cache[symbol] = value
    return value


def _eval_expr(block: str, expr: str, cache: dict) -> int:
    terms = [term.strip().strip("()") for term in expr.split("+")]
    total = 0
    for term in terms:
        if term.isdigit():
            total += int(term)
        else:
            total += _resolve_symbol(block, term, cache)
    return total


def test_python_code_config_matches_cpp_code_definitions():
    repo_root = Path(__file__).resolve().parents[2]
    cpp_defs = repo_root / "src" / "lib" / "code_definitions.h"
    src = cpp_defs.read_text(encoding="utf-8")
    get_config = _load_get_config()

    cpp_map = {
        5: "D5Config",
        7: "D7Config",
        9: "D9Config",
    }

    for distance, struct_name in cpp_map.items():
        block = _extract_struct_block(src, struct_name)
        cfg = get_config(distance)
        assert cfg.n_qubits == _extract_int(block, "N_QUBITS")
        assert cfg.n_stabs == _extract_int(block, "N_STABS")
        assert cfg.n_flags == _extract_int(block, "N_FLAGS")
        assert cfg.h_eff_rows == _extract_int(block, "H_EFF_ROWS")
        assert cfg.h_eff_cols == _extract_int(block, "H_EFF_COLS")
