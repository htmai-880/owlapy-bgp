"""Tests for BGPDataSet construction."""

from owlapy_bgp.engine import BGPDataSet


def test_dataset_accepts_sync_ontology(pizza_ontology):
    dataset = BGPDataSet(pizza_ontology)
    assert dataset.get_j_bgp_dataset() is not None


def test_dataset_accepts_owlapi_ontology(pizza_ontology):
    owlapi_ontology = pizza_ontology.get_owlapi_ontology()
    dataset = BGPDataSet.from_owlapi_ontology(owlapi_ontology)
    assert dataset.get_j_bgp_dataset() is not None


def test_dataset_accepts_committed_fixture_path(pizza_ontology_path):
    dataset = BGPDataSet(str(pizza_ontology_path))
    assert dataset.get_j_bgp_dataset() is not None
