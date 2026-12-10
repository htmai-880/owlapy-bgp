"""Shared pytest fixtures for the owlapy-bgp test suite."""

from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from owlapy.owl_ontology import SyncOntology

from owlapy_bgp.engine import BGPDataSet, QueryExecutor

PIZZA_ONTOLOGY_URL = (
    "https://raw.githubusercontent.com/iliannakollia/owl-bgp/refs/heads/master/"
    "test/org/semanticweb/sparql/owlbgp/evaluation/ontologies/pizza.owl"
)


@pytest.fixture(scope="session")
def pizza_ontology_path() -> Path:
    """Return the Pizza ontology, downloading it if necessary."""
    path = (Path(__file__).parent / "data" / "pizza.owl").resolve()
    if path.is_file():
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urlopen(PIZZA_ONTOLOGY_URL, timeout=30) as response:
            path.write_bytes(response.read())
    except (URLError, TimeoutError, OSError) as exc:
        pytest.fail(f"Could not download Pizza ontology from {PIZZA_ONTOLOGY_URL}: {exc}")

    return path


@pytest.fixture(scope="session")
def pizza_ontology(pizza_ontology_path):
    """Load the Pizza ontology once per test session."""
    return SyncOntology(str(pizza_ontology_path), load=True)


@pytest.fixture(scope="session")
def pizza_dataset(pizza_ontology):
    """Create one BGP dataset for the test session."""
    return BGPDataSet(pizza_ontology)


@pytest.fixture(scope="session")
def query_executor():
    """Provide a QueryExecutor for tests that need it."""
    return QueryExecutor()
