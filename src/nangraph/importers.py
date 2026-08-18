"""Importers — build a NanGraph from dict / YAML / JSON. Port de fromObject/fromYaml/fromJson (TS)."""

from __future__ import annotations

import json
from typing import Any

import yaml

from .graph import NanGraph
from .types import GraphNode


def _to_number(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def from_object(obj: dict[str, Any]) -> NanGraph:
    """Build a NanGraph from a normalized dict.

    Supports:
      - `{nodes: {id: props}, edges: [{from,to,relType?}]}`   (dependency-graph.yaml style)
      - `{components: [...], relationships: [{from,to,type}]}` (BYaML v0.3 style)
      - `{nodes: [GraphNode], edges: [GraphEdge-dicts]}`
    """
    graph = NanGraph()

    if not isinstance(obj, dict):
        raise TypeError("nan-graph: input must be a dict")

    # BYaML style: components + relationships
    components = obj.get("components")
    if isinstance(components, list):
        for c in components:
            cid = c.get("id") or c.get("name")
            ctype = c.get("type") or c.get("componentType")
            attrs: dict[str, Any] = {}
            cost = c.get("cost") or {}
            if not isinstance(cost, dict):
                cost = {}
            monthly = _to_number(c.get("monthly_cost") or cost.get("monthly"))
            if monthly is not None:
                attrs["monthly_cost"] = monthly
            if c.get("owner"):
                attrs["owner"] = c["owner"]
            if c.get("tags"):
                attrs["tags"] = c["tags"]
            graph.add_node(GraphNode(id=str(cid), type=ctype, label=c.get("name"), attrs=attrs))
        rels = obj.get("relationships")
        if isinstance(rels, list):
            for r in rels:
                from_ = r.get("from") or r.get("source")
                to = r.get("to") or r.get("target")
                rel_type = r.get("type") or r.get("rel_type") or r.get("relType") or "depends"
                if from_ and to:
                    graph.add_edge(str(from_), str(to), str(rel_type), r.get("label"))
        return graph

    # dependency-graph.yaml style
    nodes = obj.get("nodes")
    if isinstance(nodes, list):
        for n in nodes:
            graph.add_node(GraphNode(**n))
    elif isinstance(nodes, dict):
        for node_id, raw in nodes.items():
            if isinstance(raw, dict):
                label = raw.get("label")
                ntype = raw.get("type")
                attrs = {k: v for k, v in raw.items() if k not in ("id", "label", "type")}
                graph.add_node(GraphNode(id=str(node_id), label=label, type=ntype, attrs=attrs))
            else:
                graph.add_node(GraphNode(id=str(node_id)))
    else:
        return graph

    edges = obj.get("edges")
    if isinstance(edges, list):
        for e in edges:
            from_ = e.get("from") or e.get("source")
            to = e.get("to") or e.get("target") or e.get("targetId")
            rel_type = e.get("relType") or e.get("type") or e.get("rel_type") or "depends"
            if from_ and to:
                graph.add_edge(str(from_), str(to), str(rel_type), e.get("label"))
    return graph


def from_yaml(yaml_string: str) -> NanGraph:
    """Parse a YAML string into a NanGraph."""
    payload = yaml.safe_load(yaml_string)
    if payload is None:
        return NanGraph()
    return from_object(payload)


def from_json(json_string: str) -> NanGraph:
    """Parse a JSON string into a NanGraph."""
    return from_object(json.loads(json_string))
