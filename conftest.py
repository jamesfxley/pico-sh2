# SPDX-License-Identifier: MIT
"""Make the repository's own modules and the pinned House importable by pytest."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for entry in (ROOT, ROOT / "infra"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))
