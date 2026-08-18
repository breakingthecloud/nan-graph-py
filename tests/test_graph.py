from nangraph import NanGraph, from_object, from_yaml


class TestNanGraphCore:
    def test_adds_nodes_and_edges_autocreates(self):
        g = NanGraph()
        g.add_node({"id": "api", "type": "aws.apigateway"})
        g.add_edge("api", "lambda", "routes_to")
        assert g.has_node("api")
        assert g.has_node("lambda")  # auto-created
        assert g.node_count == 2
        assert g.edge_count == 1

    def test_get_related_directions_and_filter(self):
        g = NanGraph()
        g.add_edge("api", "lambda", "routes_to")
        g.add_edge("lambda", "ddb", "reads_writes")
        g.add_edge("user", "api", "calls")

        assert sorted(n.id for n in g.get_related("api", direction="outgoing")) == ["lambda"]
        assert sorted(n.id for n in g.get_related("api", direction="both")) == ["lambda", "user"]
        assert g.get_related("api", rel_type="reads_writes", direction="outgoing") == []
        assert [n.id for n in g.get_related("api", rel_type="routes_to", direction="outgoing")] == ["lambda"]

    def test_add_node_replaces_preserves_attrs(self):
        g = NanGraph()
        g.add_node({"id": "a", "attrs": {"owner": "team-x"}})
        g.add_node({"id": "a", "type": "aws.lambda", "attrs": {"owner": "team-y", "monthly_cost": 10}})
        assert g.get_node("a").type == "aws.lambda"
        assert g.get_node("a").attrs["owner"] == "team-y"
        assert g.get_node("a").attrs["monthly_cost"] == 10


class TestNanGraphImport:
    def test_from_object_byaml_style(self):
        g = from_object(
            {
                "components": [
                    {"id": "api", "type": "aws.apigateway", "owner": "ops", "monthly_cost": 20},
                    {"id": "lambda", "type": "aws.lambda", "monthly_cost": 5},
                ],
                "relationships": [{"from": "api", "to": "lambda", "type": "routes_to"}],
            }
        )
        assert g.node_count == 2
        assert g.get_node("api").attrs["monthly_cost"] == 20
        assert g.get_node("api").attrs["owner"] == "ops"
        assert g.edge_count == 1
        assert g.edges[0].rel_type == "routes_to"

    def test_from_yaml_dependency_graph_style(self):
        g = from_yaml(
            """
nodes:
  sofe-engine:
    type: python-library
    repo: breakingthecloud/sofe
  sofe-server-deploy:
    type: deploy-infra
edges:
  - from: sofe-engine
    to: sofe-server-deploy
    relType: bundles
"""
        )
        assert g.node_count == 2
        assert g.get_node("sofe-engine").type == "python-library"
        assert g.get_node("sofe-engine").attrs["repo"] == "breakingthecloud/sofe"
        assert g.edges[0].rel_type == "bundles"
