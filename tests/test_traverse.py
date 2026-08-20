from nangraph import (
    NanGraph,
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


def build_graph() -> NanGraph:
    return (
        NanGraph()
        .add_node({"id": "api", "type": "aws.apigateway", "attrs": {"owner": "ops", "monthly_cost": 20}})
        .add_node({"id": "lambda", "type": "aws.lambda", "attrs": {"monthly_cost": 5}})
        .add_node({"id": "ddb", "type": "aws.dynamodb", "attrs": {"monthly_cost": 30}})
        .add_node({"id": "s3", "type": "aws.s3", "attrs": {"monthly_cost": 15}})
        .add_node({"id": "cdn", "type": "aws.cloudfront", "attrs": {"owner": "ops", "monthly_cost": 8}})
        .add_edge("api", "lambda", "routes_to")
        .add_edge("lambda", "ddb", "reads_writes")
        .add_edge("lambda", "s3", "reads_writes")
        .add_edge("cdn", "api", "routes_to")
    )


class TestTraversal:
    def test_bfs_outgoing(self):
        assert sorted(traverse_bfs(build_graph(), "api")) == ["ddb", "lambda", "s3"]

    def test_bfs_rel_filter(self):
        assert traverse_bfs(build_graph(), "api", rel_types=["reads_writes"]) == []
        assert sorted(traverse_bfs(build_graph(), "lambda", rel_types=["reads_writes"])) == ["ddb", "s3"]

    def test_bfs_max_depth(self):
        assert traverse_bfs(build_graph(), "cdn", max_depth=1) == ["api"]

    def test_dfs(self):
        assert sorted(traverse_dfs(build_graph(), "api")) == ["ddb", "lambda", "s3"]


class TestBlastAndCost:
    def test_blast_radius(self):
        assert sorted(blast_radius(build_graph(), "api")) == ["ddb", "lambda", "s3"]
        assert sorted(blast_radius(build_graph(), "cdn")) == ["api", "ddb", "lambda", "s3"]

    def test_cost_chain(self):
        assert cost_chain(build_graph(), "api") == 70.0  # 20+5+30+15
        assert cost_chain(build_graph(), "cdn") == 78.0  # 8+20+5+30+15
        assert cost_chain(build_graph(), "ddb") == 30.0


class TestOwnerSpof:
    def test_team_cost(self):
        assert team_cost(build_graph(), "ops") == 28.0  # api(20) + cdn(8)
        assert team_cost(build_graph(), "nobody") == 0.0

    def test_fan_in(self):
        assert fan_in(build_graph(), "api") == 1
        assert fan_in(build_graph(), "lambda") == 1

    def test_single_points_of_failure(self):
        assert sorted(single_points_of_failure(build_graph(), 1)) == ["api", "ddb", "lambda", "s3"]
        assert single_points_of_failure(build_graph(), 3) == []

    def test_real_spof(self):
        g = NanGraph()
        g.add_edge("a", "db", "reads")
        g.add_edge("b", "db", "reads")
        g.add_edge("c", "db", "reads")
        g.add_edge("db", "sink", "writes")
        assert fan_in(g, "db") == 3
        assert single_points_of_failure(g, 3) == ["db"]


class TestImpactScore:
    def test_weights_by_distance_and_reltype(self):
        g = build_graph()
        scores = impact_score(g, "api")
        assert scores["lambda"] == 1.0
        assert scores["ddb"] == 0.5
        assert scores["s3"] == 0.5

    def test_rel_weight_and_max_depth(self):
        g = build_graph()
        scores = impact_score(g, "api", rel_weight={"routes_to": 10, "reads_writes": 1}, max_depth=1)
        assert scores["lambda"] == 10.0
        assert "ddb" not in scores


class TestCriticalPath:
    def test_shortest_chain(self):
        g = build_graph()
        assert critical_path(g, "cdn", "ddb") == ["cdn", "api", "lambda", "ddb"]
        assert critical_path(g, "api", "s3") == ["api", "lambda", "s3"]

    def test_unreachable_and_same(self):
        g = build_graph()
        assert critical_path(g, "ddb", "cdn") == []
        assert critical_path(g, "api", "api") == ["api"]


class TestCostExport:
    def test_json_and_mermaid(self):
        g = build_graph()
        out = export_cost_graph(g, title="Pipeline")
        assert len(out["json"]["nodes"]) == 5
        assert len(out["json"]["edges"]) == 4
        api = next(n for n in out["json"]["nodes"] if n["id"] == "api")
        assert api["monthly_cost"] == 20
        mermaid = out["mermaid"]
        assert "flowchart LR" in mermaid
        assert 'api["api ($20)"]' in mermaid
        assert "api -->|routes_to| lambda" in mermaid
