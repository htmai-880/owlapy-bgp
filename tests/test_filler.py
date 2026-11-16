"""Unit tests for retrieving filler-defined classes using the owlapy-bgp package."""

from pathlib import Path

import pytest
from owlapy.owl_ontology import SyncOntology

from owlapy_bgp.engine import BGPDataSet, QueryExecutor
from owlapy_bgp.utils import startJVMWithBGP

startJVMWithBGP()  # Start the JVM with the necessary classpath for owlapy-bgp

## Download
if not Path("tests/data/pizza.owl").exists():
    url = "https://raw.githubusercontent.com/iliannakollia/owl-bgp/refs/heads/master/test/org/semanticweb/sparql/owlbgp/evaluation/ontologies/pizza.owl"
    import requests

    response = requests.get(url)
    response.raise_for_status()  # Raise an error if the download failed
    Path("tests/data").mkdir(parents=True, exist_ok=True)
    with open("tests/data/pizza.owl", "wb") as f:
        f.write(response.content)


def test_find_file():
    # The BGPDataSet class should be able to find the pizza ontology file if it exists
    # if the ontology does not exist then it should raise a FileNotFoundError
    path_to_pizza_ontology = Path("tests/data/pizza.owl").resolve()
    BGPDataSet(str(path_to_pizza_ontology))

    non_existent_path = Path("tests/data/non_existent.owl").resolve()
    with pytest.raises(FileNotFoundError):
        BGPDataSet(str(non_existent_path))


def test_bgp_query_execution():
    # Load the pizza ontology

    path_to_pizza_ontology = Path("tests/data/pizza.owl").resolve()
    pizza_ontology = SyncOntology(str(path_to_pizza_ontology), load=True)
    # Create a BGPDataSet from the ontology
    # dataset = BGPDataSet(str(path_to_pizza_ontology))
    dataset = BGPDataSet(pizza_ontology)
    # Execute the query
    executor = QueryExecutor()

    # Execute a simple query
    # What are the subclasses of pizza:MeatTopping?
    query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?meat_topping WHERE { 
  ?meat_topping rdfs:subClassOf pizza:MeatTopping .
}"""

    results = executor.execute_query(query, dataset)
    assert results is not None, "The query execution should return results."
    print("Query Results:\n", results)

    # What are the known toppings of pizza:American that are also subclasses of pizza:MeatTopping?
    query = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?topping WHERE { 
  pizza:American rdfs:subClassOf [ a owl:Restriction ; 
                                   owl:onProperty pizza:hasTopping ; 
                                   owl:someValuesFrom ?topping ] . 
  ?topping rdfs:subClassOf pizza:MeatTopping . 
}"""
    results = executor.execute_query(query, dataset)
    assert results is not None, "The query execution should return results."
    print("Query Results:\n", results)

    # What are the vegetarian pizzas that have a ham topping?
    # Filter out pizzas that are owl:Nothing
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
    results = executor.execute_query(query, dataset)
    assert results is not None, "The query execution should return results."
    print("Query Results:\n", results)


def test_bgp_parallel():
    # Load the pizza ontology
    path_to_pizza_ontology = Path("tests/data/pizza.owl").resolve()
    pizza_ontology = SyncOntology(str(path_to_pizza_ontology), load=True)
    dataset = BGPDataSet(pizza_ontology)
    executor = QueryExecutor()

    # Define a simple query to execute in parallel

    # What are the subclasses of pizza:MeatTopping?
    query_1 = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?meat_topping WHERE { 
  ?meat_topping rdfs:subClassOf pizza:MeatTopping .
}"""

    # What are the known toppings of pizza:American that are also subclasses of pizza:MeatTopping?
    query_2 = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?topping WHERE { 
  pizza:American rdfs:subClassOf [ a owl:Restriction ; 
                                   owl:onProperty pizza:hasTopping ; 
                                   owl:someValuesFrom ?topping ] .
  ?topping rdfs:subClassOf pizza:MeatTopping .
}"""

    # What are pizzas that are either vegetarian or have some ham topping?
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

    # Serial and parallel execution should yield the same results
    results_serial_1 = executor.execute_query(query_1, dataset)
    results_serial_2 = executor.execute_query(query_2, dataset)
    results_serial_3 = executor.execute_query(query_3, dataset)

    from joblib import Parallel, delayed

    results_parallel = Parallel(n_jobs=3, backend="threading")(
        delayed(executor.execute_query)(query, dataset)
        for query in [query_1, query_2, query_3]
    )

    # Compare dataframes for equality
    assert results_serial_1.equals(
        results_parallel[0]
    ), "Serial and parallel results for query 1 should be the same."
    assert results_serial_2.equals(
        results_parallel[1]
    ), "Serial and parallel results for query 2 should be the same."
    assert results_serial_3.equals(
        results_parallel[2]
    ), "Serial and parallel results for query 3 should be the same."
