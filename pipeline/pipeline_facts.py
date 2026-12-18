"""Build facts for the /pipeline page, from dbt's target/ (spec listening-angles).

Reads manifest.json and run_results.json of the last `dbt build`: models per
layer, data tests, unit tests, seeds and sources, each test's last status and
its file, and the freshness rule of the raw source. Timings and timestamps are
left out on purpose, so pipeline.json changes only when the project or a test
result changes, not on every hourly run.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

DEFAULT_TARGET = Path("dbt_spotify/target")
REPO_FILES = "https://github.com/imam-db/spotify-elt/blob/main/dbt_spotify/"
LAYERS = ("staging", "intermediate", "marts")
STATUSES = ("pass", "warn", "fail", "error", "skipped")


def _period(rule: dict | None) -> str | None:
    if not rule or rule.get("count") is None:
        return None
    return f"{rule['count']} {rule['period']}"


def _test(unique_id: str, node: dict, status: str | None) -> dict:
    if node["resource_type"] == "unit_test":
        kind, model, check = "unit", node.get("model"), node["name"]
    else:
        kind = "data"
        attached = node.get("attached_node") or ""
        model = attached.rsplit(".", 1)[-1] if attached else None
        meta = node.get("test_metadata") or {}
        check = meta.get("name") or "singular"
    return {
        "id": unique_id,
        "name": node["name"],
        "kind": kind,
        "check": check,
        "model": model,
        "column": node.get("column_name"),
        "status": status or "not run",
        # dbt on Windows writes backslashes; GitHub URLs need slashes.
        "url": REPO_FILES + node["original_file_path"].replace("\\", "/"),
    }


def build(manifest: dict, run_results: dict) -> dict:
    nodes = manifest.get("nodes", {})
    unit_tests = manifest.get("unit_tests", {})
    statuses = {r["unique_id"]: r["status"] for r in run_results.get("results", [])}

    models = Counter(
        n["fqn"][1] for n in nodes.values() if n["resource_type"] == "model" and len(n["fqn"]) > 2
    )
    tests = [
        _test(uid, node, statuses.get(uid))
        for uid, node in sorted({**nodes, **unit_tests}.items())
        if node["resource_type"] in ("test", "unit_test")
    ]
    result = Counter(t["status"] for t in tests)
    freshness = [
        {
            "source": f"{s['source_name']}.{s['name']}",
            "loaded_at_field": s.get("loaded_at_field"),
            "warn_after": _period((s.get("freshness") or {}).get("warn_after")),
            "error_after": _period((s.get("freshness") or {}).get("error_after")),
        }
        for _, s in sorted(manifest.get("sources", {}).items())
    ]
    return {
        "schema_version": 1,
        "dbt_version": manifest.get("metadata", {}).get("dbt_version"),
        "counts": {
            "models": {layer: models.get(layer, 0) for layer in LAYERS},
            "data_tests": sum(t["kind"] == "data" for t in tests),
            "unit_tests": sum(t["kind"] == "unit" for t in tests),
            "seeds": sum(n["resource_type"] == "seed" for n in nodes.values()),
            "sources": len(manifest.get("sources", {})),
        },
        "last_build": {s: result.get(s, 0) for s in (*STATUSES, "not run")},
        "freshness": freshness,
        "tests": tests,
    }


def load(target_dir: Path = DEFAULT_TARGET) -> dict | None:
    """The facts, or None when dbt has not written both files yet."""
    manifest, results = target_dir / "manifest.json", target_dir / "run_results.json"
    if not (manifest.exists() and results.exists()):
        return None
    return build(
        json.loads(manifest.read_text(encoding="utf-8")),
        json.loads(results.read_text(encoding="utf-8")),
    )
