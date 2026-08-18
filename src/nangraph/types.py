"""NanGraph types — modelado sobre el core TypeScript @carloscortezcloud/nan-graph (fusión Ñan × BYaML)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class GraphNode:
    """A node in the graph — deployable unit, resource, service or document."""

    id: str
    label: str | None = None
    type: str | None = None
    attrs: dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphEdge:
    """A directed, typed relationship between two nodes."""

    from_: str
    to: str
    rel_type: str = "depends"
    label: str | None = None
