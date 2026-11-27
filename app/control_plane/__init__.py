"""ACC agent governance & research control plane (Plane C).

Stores agent charters, prompt/model registry, interaction logs, drafts (pointers
only — no case data duplication), tool allowlists and suspension switches. Case
facts remain in the system of record (acc.db case/complaint/evidence tables).
"""
from __future__ import annotations

from app.control_plane.db import SCHEMA_CP, init_control_plane

__all__ = ["SCHEMA_CP", "init_control_plane"]
