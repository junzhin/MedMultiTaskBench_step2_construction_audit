"""Bundle inputs + gold + meta into a packet for Step 3.

Inputs
------
- see configs/*

Outputs
-------
- transformed records

Boundary constraints
--------------------
- ALLOWED: build audit packets to send to Step 3
- FORBIDDEN: directly overwrite gold based on incoming audit results — must go through validators

Stage
-----
- Stage 5
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence


class AnnotationPacketBuilder:
    """Bundle inputs + gold + meta into a packet for Step 3."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError(
            "AnnotationPacketBuilder is a Stage 1 skeleton — to be implemented by Agent 2 (Data Construction)"
        )

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<AnnotationPacketBuilder stub>"

