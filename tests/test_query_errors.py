"""Tests for QueryExecutor error handling."""

import pytest


def test_missing_ontology_error():
    from owlapy_bgp.engine import BGPDataSet

    with pytest.raises(FileNotFoundError, match="Ontology file not found"):
        BGPDataSet("tests/data/does-not-exist.owl")


def test_invalid_query_is_reported_as_runtime_error(pizza_dataset, query_executor):
    with pytest.raises(RuntimeError, match="An error occurred while executing"):
        query_executor.execute_query("this is not a valid SPARQL query", pizza_dataset)
