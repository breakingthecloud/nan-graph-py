"""nan-graph — In-memory Architecture Graph engine (fusión Ñan × BYaML / SOFE Architecture Graph).

Port completo del core TypeScript `@carloscortezcloud/nan-graph`.
"""

from .graph import NanGraph
from .types import GraphEdge, GraphNode
from .traverse import (
    blast_radius,
    cost_chain,
    fan_in,
    single_points_of_failure,
    team_cost,
    traverse_bfs,
    traverse_dfs,
)
from .importers import from_json, from_object, from_yaml

__all__ = [
    "NanGraph",
    "GraphNode",
    "GraphEdge",
    "traverse_bfs",
    "traverse_dfs",
    "blast_radius",
    "cost_chain",
    "team_cost",
    "fan_in",
    "single_points_of_failure",
    "from_object",
    "from_yaml",
    "from_json",
]
