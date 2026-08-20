"""Traversal and analysis algorithms — port del core TypeScript @carloscortezcloud/nan-graph."""

from __future__ import annotations

from typing import Iterable

from .graph import NanGraph


def _matches(rel_type: str, rel_types: Iterable[str] | None) -> bool:
    if rel_types is None:
        return True
    return rel_type in rel_types


def _next_of(
    graph: NanGraph,
    node_id: str,
    direction: str,
    rel_types: Iterable[str] | None,
) -> list[str]:
    result: list[str] = []

    def push(target_id: str, rel_type_str: str) -> None:
        if rel_types is None or rel_type_str in rel_types:
            result.append(target_id)

    if direction in ("outgoing", "both"):
        for target_id, rel_type_str, _ in graph._adjacency.get(node_id, []):
            push(target_id, rel_type_str)
    if direction in ("incoming", "both"):
        for source_id, rel_type_str, _ in graph._reverse.get(node_id, []):
            push(source_id, rel_type_str)
    return list(dict.fromkeys(result))


def traverse_bfs(
    graph: NanGraph,
    start: str,
    rel_types: Iterable[str] | None = None,
    max_depth: int | None = None,
    direction: str = "outgoing",
) -> list[str]:
    """BFS traversal — reachable ids (excluding start). Mirrors TS traverseBFS."""
    from collections import deque

    visited: set[str] = set()
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    visited.add(start)
    while queue:
        node_id, depth = queue.popleft()
        if max_depth is not None and depth >= max_depth:
            continue
        for nxt in _next_of(graph, node_id, direction, rel_types):
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, depth + 1))
    visited.discard(start)
    return list(visited)


def traverse_dfs(
    graph: NanGraph,
    start: str,
    rel_types: Iterable[str] | None = None,
    max_depth: int | None = None,
    direction: str = "outgoing",
) -> list[str]:
    """DFS traversal (iterative, pre-order) — reachable ids (excluding start)."""
    visited: set[str] = set()
    stack: list[tuple[str, int]] = [(start, 0)]
    while stack:
        node_id, depth = stack.pop()
        if node_id in visited:
            continue
        visited.add(node_id)
        if max_depth is not None and depth >= max_depth:
            continue
        nexts = _next_of(graph, node_id, direction, rel_types)
        for n in reversed(nexts):
            if n not in visited:
                stack.append((n, depth + 1))
    visited.discard(start)
    return list(visited)


def blast_radius(
    graph: NanGraph,
    start: str,
    rel_types: Iterable[str] | None = None,
    max_depth: int | None = None,
) -> list[str]:
    """All nodes affected downstream if `start` fails (BFS outgoing). Mirrors SOFE blast_radius()."""
    return traverse_bfs(graph, start, rel_types=rel_types, max_depth=max_depth, direction="outgoing")


def cost_chain(
    graph: NanGraph,
    start: str,
    rel_types: Iterable[str] | None = None,
    max_depth: int | None = None,
) -> float:
    """Sum of attrs['monthly_cost'] for start + all downstream affected. Mirrors SOFE cost_chain()."""
    affected = blast_radius(graph, start, rel_types=rel_types, max_depth=max_depth)
    total = 0.0
    for node_id in affected:
        total += graph.nodes[node_id].attrs.get("monthly_cost", 0) or 0
    total += graph.nodes[start].attrs.get("monthly_cost", 0) or 0
    return round(total, 2)


def team_cost(graph: NanGraph, owner: str) -> float:
    """Sum of monthly_cost for all nodes whose attrs owner matches."""
    total = 0.0
    for node in graph.nodes.values():
        if node.attrs.get("owner") == owner:
            total += node.attrs.get("monthly_cost", 0) or 0
    return round(total, 2)


def fan_in(graph: NanGraph, node_id: str) -> int:
    """How many nodes point into node_id (incoming edges)."""
    return len(_next_of(graph, node_id, "incoming", None))


def single_points_of_failure(graph: NanGraph, threshold: int = 3) -> list[str]:
    """Nodes with fan-in >= threshold. Mirrors SOFE single_points_of_failure()."""
    return [node_id for node_id in graph.nodes if fan_in(graph, node_id) >= threshold]


def impact_score(
    graph: NanGraph,
    start: str,
    rel_types: Iterable[str] | None = None,
    max_depth: int | None = None,
    rel_weight: dict[str, float] | None = None,
    decay: float = 0.5,
) -> dict[str, float]:
    """Impact scoring — affected downstream nodes weighted by relType + distance.

    Each edge walked contributes `rel_weight[relType] * decay ** depth`.
    Returns {node: score}. Mirrors TS impactScore().
    """
    rel_weight = rel_weight or {}
    scores: dict[str, float] = {}
    from collections import deque

    visited: set[str] = {start}
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    while queue:
        node_id, depth = queue.popleft()
        if max_depth is not None and depth >= max_depth:
            continue
        for target_id, rel_type_str, _ in graph._adjacency.get(node_id, []):
            if rel_types is not None and rel_type_str not in rel_types:
                continue
            if target_id in visited:
                continue
            visited.add(target_id)
            weight = rel_weight.get(rel_type_str, 1.0)
            scores[target_id] = round(weight * (decay**depth), 2)
            queue.append((target_id, depth + 1))
    return scores


def critical_path(
    graph: NanGraph,
    start: str,
    end: str,
    rel_types: Iterable[str] | None = None,
) -> list[str]:
    """Shortest dependency chain from `start` to `end` (BFS outgoing).

    Returns [start, ..., end], or [] if unreachable. Mirrors TS criticalPath().
    """
    if start == end:
        return [start]
    from collections import deque

    prev: dict[str, str] = {}
    visited: set[str] = {start}
    queue: deque[str] = deque([start])
    while queue:
        current = queue.popleft()
        if current == end:
            break
        for target_id, rel_type_str, _ in graph._adjacency.get(current, []):
            if rel_types is not None and rel_type_str not in rel_types:
                continue
            if target_id in visited:
                continue
            visited.add(target_id)
            prev[target_id] = current
            queue.append(target_id)
    if end not in visited:
        return []
    path: list[str] = []
    cursor: str | None = end
    while cursor is not None:
        path.insert(0, cursor)
        cursor = prev.get(cursor)
    return path


def export_cost_graph(
    graph: NanGraph,
    title: str | None = None,
) -> dict:
    """Cost-annotated graph export: JSON nodes/edges with monthly_cost + Mermaid flowchart.

    Mirrors TS exportCostGraph(). Returns {"json": {...}, "mermaid": str}.
    """
    nodes = [
        {"id": n.id, "label": n.label, "type": n.type, "attrs": n.attrs, "monthly_cost": n.attrs.get("monthly_cost", 0) or 0}
        for n in graph.nodes.values()
    ]
    edges = [{"from": e.from_, "to": e.to, "relType": e.rel_type, "label": e.label} for e in graph.edges]
    json_payload = {"nodes": nodes, "edges": edges}

    lines: list[str] = []
    if title:
        lines.append(f"---\ntitle: {title}\n---")
    lines.append("flowchart LR")
    for n in nodes:
        label = n["label"] or n["id"]
        lines.append(f'  {n["id"]}["{label} (${n["monthly_cost"]})"]')
    for e in edges:
        lines.append(f'  {e["from"]} -->|{e["relType"]}| {e["to"]}')
    return {"json": json_payload, "mermaid": "\n".join(lines)}
