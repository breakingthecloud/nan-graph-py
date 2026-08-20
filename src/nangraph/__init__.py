"""nan-graph — In-memory Architecture Graph engine (fusión Ñan × BYaML / SOFE Architecture Graph).

Port completo del core TypeScript `@carloscortezcloud/nan-graph`.
"""

from .graph import NanGraph
from .types import GraphEdge, GraphNode
from .traverse import (
    blast_radius,
    cost_chain,
    critical_path,
    export_cost_graph,
    fan_in,
    impact_score,
    single_points_of_failure,
    team_cost,
    traverse_bfs,
    traverse_dfs,
)
from .importers import from_json, from_object, from_yaml
from .storage import (
    SqliteGraphStore,
    from_ng_bytes,
    load_ng,
    save_ng,
    to_ng_bytes,
)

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
    "impact_score",
    "critical_path",
    "export_cost_graph",
    "to_ng_bytes",
    "from_ng_bytes",
    "save_ng",
    "load_ng",
    "SqliteGraphStore",
    "from_object",
    "from_yaml",
    "from_json",
]
