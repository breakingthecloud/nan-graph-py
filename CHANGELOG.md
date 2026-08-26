# NanGraph-Py Changelog

> Historial público de `nan-graph` (PyPI) — https://pypi.org/project/nan-graph/
> Repo: https://github.com/breakingthecloud/nan-graph-py · TS: `@carloscortezcloud/nan-graph` https://www.npmjs.com/package/@carloscortezcloud/nan-graph

Última actualización: **2026-08-25** · `v0.1.0` · Verificado `git tag` + `PyPI`.

---

## Overview

| Versión | Git tag | Fecha (git) | Fecha (PyPI) | Resumen |
|---------|---------|-------------|--------------|---------|
| **0.1.0** | `v0.1.0` | 2026-08-17 | 2026-08-17 | Python port del core TS + blast_radius_webapp.py |

---

## v0.1.0 — 2026-08-17 — Python port

**Tag:** `v0.1.0` @ `ca22eb6` · **PyPI:** `nan-graph 0.1.0` · `whl` + `tar.gz`

- Port Python del core TS — `nan_graph` con `traverse`, `blast_radius`, `impact_score`, `critical_path`, `export_cost_graph` + `blast_radius_webapp.py` (paridad con TS v0.1.0–v0.2.0)
- `pip install nan-graph` + `msgpack`, `PyYAML`

```python
from nan_graph import NanGraph
g = NanGraph(); g.add_node({"id": "api"}); g.add_edge({"from_": "api", "to": "db", "relation": "dependsOn"})
g.blast_radius("api")
```

---

## Verificación

```bash
git tag --list | sort -V
curl -s https://pypi.org/pypi/nan-graph/json | jq .info.version
```
