import os
import tempfile

from nangraph import (
    NanGraph,
    SqliteGraphStore,
    blast_radius,
    cost_chain,
    from_ng_bytes,
    to_ng_bytes,
)
from nangraph.types import GraphEdge


def build_graph() -> NanGraph:
    return (
        NanGraph()
        .add_node({"id": "api", "type": "aws.apigateway", "attrs": {"owner": "ops", "monthly_cost": 20}})
        .add_node({"id": "lambda", "type": "aws.lambda", "attrs": {"monthly_cost": 5}})
        .add_node({"id": "ddb", "type": "aws.dynamodb", "attrs": {"monthly_cost": 30}})
        .add_node({"id": "s3", "type": "aws.s3", "attrs": {"monthly_cost": 15}})
        .add_edge("api", "lambda", "routes_to")
        .add_edge("lambda", "ddb", "reads_writes")
        .add_edge("lambda", "s3", "reads_writes")
    )


def tmp_path(name: str) -> str:
    return os.path.join(tempfile.mkdtemp(), name)


class TestNgBinary:
    def test_roundtrip_preserves_nodes_edges_attrs(self):
        g = build_graph()
        restored = from_ng_bytes(to_ng_bytes(g))
        assert restored.node_count == 4
        assert restored.edge_count == 3
        assert restored.get_node("api").attrs["monthly_cost"] == 20
        assert restored.get_node("lambda").type == "aws.lambda"

    def test_roundtrip_preserves_algorithms(self):
        g = build_graph()
        restored = from_ng_bytes(to_ng_bytes(g))
        assert sorted(blast_radius(restored, "api")) == ["ddb", "lambda", "s3"]
        assert cost_chain(restored, "api") == 70.0

    def test_rejects_bad_magic(self):
        import pytest

        with pytest.raises(ValueError, match="bad magic"):
            from_ng_bytes(b"\x00\x01\x02\x03\x04\x05\x06\x07")


class TestSqlite:
    def test_save_load_survives_restart(self):
        db = tmp_path("graph.db")
        store = SqliteGraphStore(db)
        store.save(build_graph())
        store.close()

        fresh = SqliteGraphStore(db)
        g = fresh.load()
        assert g.node_count == 4
        assert g.edge_count == 3
        assert cost_chain(g, "api") == 70.0
        fresh.close()

    def test_append_incremental(self):
        db = tmp_path("append.db")
        store = SqliteGraphStore(db)
        store.save(build_graph())
        store.append(
            nodes=[{"id": "cdn", "type": "aws.cloudfront", "attrs": {"monthly_cost": 8}}],
            edges=[GraphEdge(from_="cdn", to="api", rel_type="routes_to")],
        )
        g = store.load()
        assert g.node_count == 5
        assert g.edge_count == 4
        assert sorted(blast_radius(g, "cdn")) == ["api", "ddb", "lambda", "s3"]
        store.close()
