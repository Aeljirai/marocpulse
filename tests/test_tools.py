from types import SimpleNamespace

import pytest

from agent import tools


@pytest.fixture
def executed(monkeypatch):
    """Replace BigQuery with a fake client and record the queries really executed."""
    executed = []

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def query(self, sql, job_config):
            if not job_config.dry_run:
                executed.append(sql)
            words = [word.strip("`;") for word in sql.split()]
            tables = [
                SimpleNamespace(dataset_id=dataset, table_id=table)
                for dataset, _, table in (word.partition(".") for word in words)
                if table
            ]
            return SimpleNamespace(
                statement_type=words[0],
                referenced_tables=tables,
                result=lambda max_results: [{"n": 1}],
            )

    monkeypatch.setenv("GCP_PROJECT", "test")
    monkeypatch.setenv("GCP_REGION", "europe-west9")
    monkeypatch.setattr(tools.bigquery, "Client", FakeClient)
    return executed


def test_select_on_marts_is_executed(executed):
    assert tools.query_sql("SELECT n FROM marts.dim_articles") == {"rows": [{"n": "1"}]}
    assert len(executed) == 1


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM marts.dim_articles WHERE TRUE",
        "DROP TABLE marts.dim_articles",
        "SELECT n FROM raw.news",
    ],
)
def test_forbidden_queries_never_run(executed, sql):
    assert "error" in tools.query_sql(sql)
    assert executed == []
