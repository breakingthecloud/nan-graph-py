"""nan-graph (Python) example — webapp pipeline: blast radius + cost chain.

Prereq: pip install nan-graph   (o: pnpm — no; usa pip/uv)
Run:   python examples/blast_radius_webapp.py
"""
from nangraph import NanGraph, blast_radius, cost_chain, fan_in, single_points_of_failure

# serverless webapp pipeline (mismo grafo que el example TS)
g = (
    NanGraph()
    .add_node({"id": "cdn", "type": "aws.cloudfront", "attrs": {"owner": "web", "monthly_cost": 25}})
    .add_node({"id": "api", "type": "aws.apigateway", "attrs": {"owner": "web", "monthly_cost": 20}})
    .add_node({"id": "auth", "type": "aws.lambda", "attrs": {"owner": "platform", "monthly_cost": 12}})
    .add_node({"id": "orders", "type": "aws.lambda", "attrs": {"owner": "web", "monthly_cost": 30}})
    .add_node({"id": "orders-db", "type": "aws.dynamodb", "attrs": {"owner": "web", "monthly_cost": 45}})
    .add_node({"id": "users-db", "type": "aws.dynamodb", "attrs": {"owner": "platform", "monthly_cost": 18}})
    .add_node({"id": "files", "type": "aws.s3", "attrs": {"owner": "web", "monthly_cost": 9}})
    .add_edge("cdn", "api", "routes_to")
    .add_edge("api", "auth", "routes_to")
    .add_edge("api", "orders", "routes_to")
    .add_edge("orders", "orders-db", "reads_writes")
    .add_edge("auth", "users-db", "reads_writes")
    .add_edge("orders", "files", "reads_writes")
)

print(f"Nodes: {g.node_count} | Edges: {g.edge_count}\n")

for node_id in ["cdn", "api", "orders"]:
    radius = blast_radius(g, node_id)
    print(f"● {node_id} — blast radius ({len(radius)}): {', '.join(radius)}")
    print(f"   cost chain ($/mes hacia abajo): ${cost_chain(g, node_id)}")

print(f"\nFan-in de 'orders-db': {fan_in(g, 'orders-db')}")
spofs = single_points_of_failure(g, 2)
print("SPOF (fan-in >= 2):", ", ".join(spofs) if spofs else "(ninguno)")
