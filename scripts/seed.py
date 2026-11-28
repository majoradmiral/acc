"""Rebuild the SQLite database with the three benchmark cases."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import connect
from app.services.seed import seed_benchmark_cases


database = os.getenv("ACC_DATABASE", "acc.db")
path = Path(database)
if path.exists():
    path.unlink()

connection = connect(database)
case_ids = seed_benchmark_cases(connection, reset=True)
print(f"Seeded {len(case_ids)} cases in {database}: {', '.join(case_ids)}")
