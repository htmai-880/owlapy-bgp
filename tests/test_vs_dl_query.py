"""Integration tests of SPARQL queries against equivalent DL queries."""

import pytest

from owlapy.class_expression import (
    OWLClass,
    OWLObjectIntersectionOf,
    OWLObjectSomeValuesFrom,
    OWLObjectUnionOf,
)
from owlapy.converter import owl_expression_to_sparql
from owlapy.owl_property import OWLObjectProperty
from owlapy.owl_reasoner import SyncReasoner

PIZZA_NAMESPACE = "http://www.co-ode.org/ontologies/pizza/pizza.owl#"


def _iri_set(items):
    """Convert OWL entities or SPARQL strings to a set of IRI strings."""
    result = set()
    for item in items:
        iri = item.to_string_id() if hasattr(item, "to_string_id") else str(item)
        result.add(iri.removeprefix("<").removesuffix(">"))
    return result


@pytest.fixture(scope="session")
def pizza_reasoner(pizza_ontology):
    return SyncReasoner(pizza_ontology)


@pytest.mark.parametrize("class_name", ["Pizza", "VegetarianPizza", "AmericanHot"])
def test_named_class_subclasses_match_sparql(
    pizza_reasoner, pizza_dataset, query_executor, class_name
):
    target = OWLClass(PIZZA_NAMESPACE + class_name)

    dl_result = _iri_set(
        pizza_reasoner.sub_classes(target, direct=False, include_bottom_entity=False)
    )

    sparql = f"""
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX pizza: <{PIZZA_NAMESPACE}>
SELECT DISTINCT ?x WHERE {{
  ?x rdfs:subClassOf <{target.to_string_id()}> .
  FILTER (?x != <{target.to_string_id()}>)
  FILTER (?x != owl:Nothing)
}}
"""
    dataframe = query_executor.execute_query(sparql, pizza_dataset)
    sparql_result = set(dataframe["x"])

    assert dl_result == sparql_result


@pytest.mark.parametrize(
    "expression",
    [
        OWLClass(PIZZA_NAMESPACE + "Pizza"),
        OWLObjectIntersectionOf(
            [
                OWLClass(PIZZA_NAMESPACE + "Pizza"),
                OWLClass(PIZZA_NAMESPACE + "VegetarianPizza"),
            ]
        ),
        OWLObjectSomeValuesFrom(
            OWLObjectProperty(PIZZA_NAMESPACE + "hasTopping"),
            OWLClass(PIZZA_NAMESPACE + "MeatTopping"),
        ),
        OWLObjectUnionOf(
            [
                OWLClass(PIZZA_NAMESPACE + "MeatPizza"),
                OWLClass(PIZZA_NAMESPACE + "VegetarianPizza"),
            ]
        ),
    ],
)
def test_class_expression_instances_match_sparql(
    pizza_reasoner, pizza_dataset, query_executor, expression
):
    dl_result = _iri_set(pizza_reasoner.instances(expression, direct=False))

    sparql = owl_expression_to_sparql(
        expression,
        root_variable="?x",
        named_individuals=True,
        validate=True,
    )
    dataframe = query_executor.execute_query(sparql, pizza_dataset)
    sparql_result = set(dataframe["x"])

    assert dl_result == sparql_result
