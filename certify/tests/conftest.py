"""Makes the repository root importable, so that the tests can import ``certify`` and ``twoflag``."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
