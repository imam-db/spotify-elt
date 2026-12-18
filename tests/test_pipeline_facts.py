"""pipeline_facts: counts and test results from dbt's manifest and run_results."""

import json

from pipeline import pipeline_facts as pf

MANIFEST = {
    "metadata": {"dbt_version": "1.11.0"},
    "nodes": {
        "model.p.stg": {"resource_type": "model", "fqn": ["p", "staging", "stg"]},
        "model.p.int": {"resource_type": "model", "fqn": ["p", "intermediate", "int"]},
        "model.p.top": {"resource_type": "model", "fqn": ["p", "marts", "stats", "top"]},
        "model.p.dim": {"resource_type": "model", "fqn": ["p", "marts", "dimensions", "dim"]},
        "seed.p.origin": {"resource_type": "seed", "fqn": ["p", "origin"]},
        "test.p.unique_stg_id.1": {
            "resource_type": "test",
            "name": "unique_stg_id",
            "attached_node": "model.p.stg",
            "column_name": "id",
            "test_metadata": {"name": "unique"},
            "original_file_path": "models/staging/_stg.yml",
        },
        "test.p.shares_sum_to_one": {
            "resource_type": "test",
            "name": "shares_sum_to_one",
            "attached_node": None,
            "column_name": None,
            "original_file_path": "tests/shares_sum_to_one.sql",
        },
        "test.p.unknown_share": {
            "resource_type": "test",
            "name": "unknown_share",
            "original_file_path": "tests/unknown_share.sql",
        },
    },
    "unit_tests": {
        "unit_test.p.int.rules": {
            "resource_type": "unit_test",
            "name": "rules",
            "model": "int",
            "original_file_path": "models\\intermediate\\_int.yml",  # as dbt writes it on Windows
        }
    },
    "sources": {
        "source.p.raw.plays": {
            "source_name": "raw",
            "name": "plays",
            "loaded_at_field": "ingested_at",
            "freshness": {
                "warn_after": {"count": 6, "period": "hour"},
                "error_after": {"count": None, "period": None},
            },
        }
    },
}

RUN_RESULTS = {
    "results": [
        {"unique_id": "model.p.stg", "status": "success", "execution_time": 0.2},
        {"unique_id": "test.p.unique_stg_id.1", "status": "pass", "execution_time": 0.1},
        {"unique_id": "test.p.shares_sum_to_one", "status": "fail", "execution_time": 0.3},
        {"unique_id": "unit_test.p.int.rules", "status": "pass", "execution_time": 0.4},
    ]
}


def test_counts_and_results():
    facts = pf.build(MANIFEST, RUN_RESULTS)
    assert facts["counts"] == {
        "models": {"staging": 1, "intermediate": 1, "marts": 2},
        "data_tests": 3,
        "unit_tests": 1,
        "seeds": 1,
        "sources": 1,
    }
    assert facts["last_build"] == {
        "pass": 2, "warn": 0, "fail": 1, "error": 0, "skipped": 0, "not run": 1,
    }  # fmt: skip
    assert facts["freshness"] == [
        {
            "source": "raw.plays",
            "loaded_at_field": "ingested_at",
            "warn_after": "6 hour",
            "error_after": None,
        }
    ]


def test_each_test_links_to_its_file():
    tests = {t["id"]: t for t in pf.build(MANIFEST, RUN_RESULTS)["tests"]}
    assert list(tests) == sorted(tests)
    assert tests["test.p.unique_stg_id.1"] == {
        "id": "test.p.unique_stg_id.1",
        "name": "unique_stg_id",
        "kind": "data",
        "check": "unique",
        "model": "stg",
        "column": "id",
        "status": "pass",
        "url": pf.REPO_FILES + "models/staging/_stg.yml",
    }
    assert tests["test.p.shares_sum_to_one"]["check"] == "singular"
    assert tests["test.p.shares_sum_to_one"]["model"] is None
    assert tests["unit_test.p.int.rules"]["kind"] == "unit"
    assert tests["unit_test.p.int.rules"]["model"] == "int"
    assert tests["unit_test.p.int.rules"]["url"] == pf.REPO_FILES + "models/intermediate/_int.yml"
    assert tests["test.p.unknown_share"]["status"] == "not run"


def test_no_timings_so_reruns_give_the_same_file(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    first = dict(RUN_RESULTS)
    (tmp_path / "run_results.json").write_text(json.dumps(first), encoding="utf-8")
    a = pf.load(tmp_path)
    slower = {"results": [{**r, "execution_time": 9.9} for r in RUN_RESULTS["results"]]}
    (tmp_path / "run_results.json").write_text(json.dumps(slower), encoding="utf-8")
    assert pf.load(tmp_path) == a
    assert "execution_time" not in json.dumps(a)


def test_missing_target_gives_none(tmp_path):
    assert pf.load(tmp_path) is None
    (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    assert pf.load(tmp_path) is None
