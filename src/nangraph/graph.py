"""NanGraph — in-memory directed multi-graph with typed relationships.

Port del core TypeScript `@carloscortezcloud/nan-graph`. Extraído de SOFE `architecture.py`
+ cc-mng `data.ts`. Sin Neo4j — puro in-memory.
"""

from __future__ import annotations

from typing import Any

from .types import GraphEdge, GraphNode


class NanGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, GraphNode] = {}
        self.edges: list[GraphEdge] = []
        self._adjacency: dict[str, list[tuple[str, str, str | None]]] = {}
        self._reverse: dict[str, list[tuple[str, str, str | None]]] = {}

    def add_node(self, node: GraphNode | dict[str, Any]) -> "NanGraph":
        if isinstance(node, dict):
            node = GraphNode(**node)
        self.nodes[node.id] = node
        return self

    def get_node(self, node_id: str) -> GraphNode | None:
        return self.nodes.get(node_id)

    def has_node(self, node_id: str) -> bool:
        return node_id in self.nodes

    def add_edge(
        self,
        from_id: str,
        to_id: str,
        rel_type: str = "depends",
        label: str | None = None,
    ) -> "NanGraph":
        if from_id not in self.nodes:
            self.add_node(GraphNode(id=from_id))
        if to_id not in self.nodes:
            self.add_node(GraphNode(id=to_id))
        edge = GraphEdge(from_=from_id, to=to_id, rel_type=rel_type, label=label)
        self.edges.append(edge)
        self._adjacency.setdefault(from_id, []).append((to_id, rel_type, label))
        self._reverse.setdefault(to_id, []).append((from_id, rel_type, label))
        return self

    def get_related(
        self,
        node_id: str,
        rel_type: str | None = None,
        direction: str = "outgoing",
    ) -> list[GraphNode]:
        """Mirrors TS getRelated: 'outgoing' | 'incoming' | 'both'."""
        result: list[GraphNode] = []

        def push(target_id: str, rtype: str) -> None:
            if rel_type is None or rtype == rel_type:
                node = self.nodes.get(target_id)
                if node is not None:
                    result.append(node)

        if direction in ("outgoing", "both"):
            for target_id, rtype, _ in self._adjacency.get(node_id, []):
                push(target_id, rtype)
        if direction in ("incoming", "both"):
            for source_id, rtype, _ in self._reverse.get(node_id, []):
                push(source_id, rtype)
        return result

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges)
