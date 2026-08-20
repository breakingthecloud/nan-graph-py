"""Storage layer — port del core TypeScript @carloscortezcloud/nan-graph (Ñan-004).

Dos backends opcionales sobre el core in-memory:
  N2 · `.ngb` binario nativo — snapshot/restore round-trip portable (msgpack)
  N3 · SQLite embebido      — save/load/append incremental (sqlite3 stdlib)

Sin storage, nan-graph sigue funcionando igual (in-memory). El formato `.ngb`
es idéntico al TS → un grafo guardado en un stack se lee en el otro.
"""

from __future__ import annotations

import sqlite3
import struct
from typing import Any

import msgpack

from .graph import NanGraph
from .types import GraphEdge, GraphNode

NGB_MAGIC = b"NGPH"
NGB_VERSION = 1


# ── helpers de serialización ────────────────────────────────────────────────


def _node_to_dict(n: GraphNode) -> dict[str, Any]:
    d: dict[str, Any] = {"id": n.id}
    if n.label is not None:
        d["label"] = n.label
    if n.type is not None:
        d["type"] = n.type
    d["attrs"] = n.attrs or {}
    return d


def _edge_to_dict(e: GraphEdge) -> dict[str, Any]:
    d: dict[str, Any] = {"from": e.from_, "to": e.to, "relType": e.rel_type}
    if e.label is not None:
        d["label"] = e.label
    return d


def _as_node(n: GraphNode | dict[str, Any]) -> GraphNode:
    if isinstance(n, GraphNode):
        return n
    return GraphNode(
        id=n["id"],
        label=n.get("label"),
        type=n.get("type"),
        attrs=n.get("attrs", {}) or {},
    )


def _as_edge(e: GraphEdge | dict[str, Any]) -> GraphEdge:
    if isinstance(e, GraphEdge):
        return e
    return GraphEdge(
        from_=e["from"] if "from" in e else e["from_id"],
        to=e["to"],
        rel_type=e.get("relType", e.get("rel_type", "depends")),
        label=e.get("label"),
    )


def _to_snapshot(graph: NanGraph) -> dict[str, Any]:
    return {
        "format": "nan-graph",
        "version": NGB_VERSION,
        "nodes": [_node_to_dict(n) for n in graph.nodes.values()],
        "edges": [_edge_to_dict(e) for e in graph.edges],
    }


def _from_snapshot(snap: dict[str, Any]) -> NanGraph:
    g = NanGraph()
    for n in snap["nodes"]:
        g.add_node(
            GraphNode(
                id=n["id"],
                label=n.get("label"),
                type=n.get("type"),
                attrs=n.get("attrs", {}) or {},
            )
        )
    for e in snap["edges"]:
        g.add_edge(
            from_id=e["from"],
            to_id=e["to"],
            rel_type=e.get("relType", "depends"),
            label=e.get("label"),
        )
    return g


# ── N2 · Formato binario .ngb (msgpack) ─────────────────────────────────────


def to_ng_bytes(graph: NanGraph) -> bytes:
    """Serializa el grafo a bytes `.ngb` (header mágico + msgpack del snapshot)."""
    payload = msgpack.packb(_to_snapshot(graph), use_bin_type=True)
    header = NGB_MAGIC + struct.pack(">I", len(payload))
    return header + payload


def from_ng_bytes(data: bytes) -> NanGraph:
    """Deserializa bytes `.ngb` a un NanGraph (valida magic + version)."""
    if len(data) < len(NGB_MAGIC) + 4:
        raise ValueError("Invalid .ngb: too short")
    if data[: len(NGB_MAGIC)] != NGB_MAGIC:
        raise ValueError("Invalid .ngb: bad magic")
    (payload_len,) = struct.unpack(">I", data[len(NGB_MAGIC) : len(NGB_MAGIC) + 4])
    payload = data[len(NGB_MAGIC) + 4 : len(NGB_MAGIC) + 4 + payload_len]
    snap = msgpack.unpackb(payload, raw=False)
    if snap.get("format") != "nan-graph":
        raise ValueError("Invalid .ngb: wrong format")
    if snap.get("version") != NGB_VERSION:
        raise ValueError(f"Unsupported .ngb version: {snap.get('version')}")
    return _from_snapshot(snap)


def save_ng(graph: NanGraph, path: str) -> None:
    """Escribe el grafo como `.ngb` a un archivo."""
    with open(path, "wb") as f:
        f.write(to_ng_bytes(graph))


def load_ng(path: str) -> NanGraph:
    """Lee un `.ngb` desde archivo."""
    with open(path, "rb") as f:
        return from_ng_bytes(f.read())


# ── N3 · Storage SQLite embebido (sqlite3 stdlib) ───────────────────────────


class SqliteGraphStore:
    """Storage SQLite embebido sobre un archivo `.db` (sqlite3 stdlib, WAL mode)."""

    def __init__(self, path: str, wal: bool = True) -> None:
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        if wal:
            self._conn.execute("PRAGMA journal_mode = WAL;")
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                type TEXT,
                label TEXT,
                attrs_json TEXT
            );
            CREATE TABLE IF NOT EXISTS edges (
                from_id TEXT NOT NULL,
                to_id TEXT NOT NULL,
                rel_type TEXT NOT NULL,
                label TEXT,
                weight REAL
            );
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_edges_from ON edges(from_id);
            CREATE INDEX IF NOT EXISTS idx_edges_to ON edges(to_id);
            CREATE INDEX IF NOT EXISTS idx_nodes_type ON nodes(type);
            """
        )
        self._conn.commit()

    def save(self, graph: NanGraph) -> None:
        """Inserta/actualiza el grafo completo (upsert, transacción atómica)."""
        cur = self._conn
        with cur:
            cur.execute("DELETE FROM edges")
            cur.execute("DELETE FROM nodes")
            cur.executemany(
                "INSERT OR REPLACE INTO nodes(id, type, label, attrs_json) VALUES(?,?,?,?)",
                [
                    (n.id, n.type, n.label, _json(n.attrs or {}))
                    for n in graph.nodes.values()
                ],
            )
            cur.executemany(
                "INSERT INTO edges(from_id, to_id, rel_type, label, weight) VALUES(?,?,?,?,?)",
                [(e.from_, e.to, e.rel_type, e.label, None) for e in graph.edges],
            )
            cur.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES(?,?)", ("source", "nan-graph")
            )

    def load(self) -> NanGraph:
        """Hidrata un NanGraph desde la base."""
        g = NanGraph()
        for row in self._conn.execute("SELECT id, type, label, attrs_json FROM nodes"):
            g.add_node(
                GraphNode(
                    id=row["id"],
                    type=row["type"],
                    label=row["label"],
                    attrs=_json_loads(row["attrs_json"]),
                )
            )
        for row in self._conn.execute("SELECT from_id, to_id, rel_type, label FROM edges"):
            g.add_edge(
                from_id=row["from_id"],
                to_id=row["to_id"],
                rel_type=row["rel_type"],
                label=row["label"],
            )
        return g

    def append(self, nodes: list[GraphNode | dict[str, Any]] | None = None, edges: list[GraphEdge | dict[str, Any]] | None = None) -> None:
        """Agrega nodos/aristas de forma incremental sin perder los existentes."""
        cur = self._conn
        with cur:
            for n in nodes or []:
                node = _as_node(n)
                cur.execute(
                    "INSERT OR REPLACE INTO nodes(id, type, label, attrs_json) VALUES(?,?,?,?)",
                    (node.id, node.type, node.label, _json(node.attrs or {})),
                )
            for e in edges or []:
                edge = _as_edge(e)
                cur.execute(
                    "INSERT INTO edges(from_id, to_id, rel_type, label, weight) VALUES(?,?,?,?,?)",
                    (edge.from_, edge.to, edge.rel_type, edge.label, None),
                )

    def close(self) -> None:
        self._conn.close()


def _json(obj: dict[str, Any]) -> str:
    import json

    return json.dumps(obj, default=str)


def _json_loads(s: str | None) -> dict[str, Any]:
    import json

    if not s:
        return {}
    return json.loads(s)


__all__ = [
    "to_ng_bytes",
    "from_ng_bytes",
    "save_ng",
    "load_ng",
    "SqliteGraphStore",
]
