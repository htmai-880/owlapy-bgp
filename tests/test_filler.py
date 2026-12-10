"""Integration tests for the owlapy-bgp package."""

from pathlib import Path

import pytest

from owlapy_bgp.engine import BGPDataSet, QueryExecutor


def test_find_file(pizza_ontology_path):
    # The BGPDataSet class should find an existing ontology file.
    BGPDataSet(str(pizza_ontology_path))

    non_existent_path = Path("tests/data/non_existent.owl").resolve()
    with pytest.raises(FileNotFoundError):
        BGPDataSet(str(non_existent_path))


def test_bgp_query_execution(pizza_dataset):
    executor = QueryExecutor()

    query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?meat_topping WHERE { 
  ?meat_topping rdfs:subClassOf pizza:MeatTopping .
}"""

    results = executor.execute_query(query, pizza_dataset)
    assert results is not None, "The query execution should return results."

    query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?topping WHERE { 
  pizza:American rdfs:subClassOf [ a owl:Restriction ; 
                                   owl:onProperty pizza:hasTopping ; 
                                   owl:someValuesFrom ?topping ] . 
  ?topping rdfs:subClassOf pizza:MeatTopping . 
}"""

    results = executor.execute_query(query, pizza_dataset)
    assert results is not None, "The query execution should return results."

    query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?p ?topping WHERE {
  {
    ?p rdfs:subClassOf [ a owl:Restriction ;
                         owl:onProperty pizza:hasTopping ;
                         owl:someValuesFrom ?topping ] .
    ?topping rdfs:subClassOf pizza:MeatTopping .
  } UNION {
    ?p rdfs:subClassOf pizza:VegetarianPizza .
  }
  FILTER (?p != owl:Nothing)
}"""

    results = executor.execute_query(query, pizza_dataset)
    assert results is not None, "The query execution should return results."


def test_bgp_parallel(pizza_dataset):
    executor = QueryExecutor()

    query_1 = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
SELECT ?meat_topping WHERE { 
  ?meat_topping rdfs:subClassOf pizza:MeatTopping .
}"""

    query_2 = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?topping WHERE { 
  pizza:American rdfs:subClassOf [ a owl:Restriction ; 
                                   owl:onProperty pizza:hasTopping ; 
                                   owl:someValuesFrom ?topping ] .
  ?topping rdfs:subClassOf pizza:MeatTopping .
}"""

    query_3 = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?p ?topping WHERE {
  {
    ?p rdfs:subClassOf [ a owl:Restriction ;
                         owl:onProperty pizza:hasTopping ;
                         owl:someValuesFrom ?topping ] .
    ?topping rdfs:subClassOf pizza:MeatTopping .
  } UNION {
    ?p rdfs:subClassOf pizza:VegetarianPizza .
  }
  FILTER (?p != owl:Nothing)
}"""

    serial_results = [
        executor.execute_query(query, pizza_dataset)
        for query in (query_1, query_2, query_3)
    ]

    from joblib import Parallel, delayed

    parallel_results = Parallel(n_jobs=3, backend="threading")(
        delayed(executor.execute_query)(query, pizza_dataset)
        for query in (query_1, query_2, query_3)
    )

    for serial, parallel in zip(serial_results, parallel_results, strict=True):
        assert serial.equals(parallel)

    engine_ids = Parallel(n_jobs=3, backend="threading")(
        delayed(lambda: id(executor._engine))() for _ in range(3)
    )
    assert len(set(engine_ids)) == 1
    assert hasattr(executor, "_query_lock")
    assert not hasattr(executor, "_thread_local")


def test_bgp_ask_queries(pizza_dataset):
    executor = QueryExecutor()

    true_query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
ASK {
  pizza:American rdfs:subClassOf pizza:Pizza .
}"""
    true_result = executor.execute_query(true_query, pizza_dataset)
    assert true_result.shape == (1, 1)
    assert bool(true_result.loc[0, "ASK"])

    false_query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
ASK {
  pizza:American rdfs:subClassOf pizza:VegetarianPizza .
}"""
    false_result = executor.execute_query(false_query, pizza_dataset)
    assert false_result.shape == (1, 1)
    assert not bool(false_result.loc[0, "ASK"])


def test_bgp_ask_complex(pizza_dataset):
    executor = QueryExecutor()

    complex_query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
ASK {
  pizza:American rdfs:subClassOf [ a owl:Restriction ;
                                   owl:onProperty pizza:hasTopping ;
                                   owl:someValuesFrom pizza:MeatTopping ] .
}"""
    complex_result = executor.execute_query(complex_query, pizza_dataset)
    assert complex_result.shape == (1, 1)
    assert bool(complex_result.loc[0, "ASK"])
