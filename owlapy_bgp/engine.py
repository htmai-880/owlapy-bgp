import threading
from typing import Any
from pathlib import Path

import jpype
import pandas as pd
from owlapy.owl_ontology import SyncOntology


class BGPDataSet:
    def __init__(self, ontology: SyncOntology | str):
        if not jpype.isJVMStarted():
            from owlapy.static_funcs import startJVM

            startJVM()  # Ensure the JVM is started before creating the dataset
        # noinspection PyUnresolvedReferences
        from org.semanticweb.sparql.arq import OWLOntologyDataSet

        if isinstance(ontology, str):
            # This is a path.
            if not Path(ontology).exists():
                raise FileNotFoundError(f"Ontology file not found: {ontology}")

            from java.io import File

            j_file = File(ontology)
            self._j_bgp_dataset = OWLOntologyDataSet(j_file, None)
        else:
            self.ontology = ontology
            self._j_bgp_dataset = OWLOntologyDataSet(
                self.ontology.get_owlapi_ontology(), None
            )

    @staticmethod
    def from_owlapi_ontology(owlapi_ontology) -> "BGPDataSet":
        """Create a BGPDataSet from an existing OWLAPI ontology."""
        if not jpype.isJVMStarted():
            from owlapy.static_funcs import startJVM

            startJVM()  # Ensure the JVM is started before creating the dataset
        # noinspection PyUnresolvedReferences
        from org.semanticweb.sparql.arq import OWLOntologyDataSet

        j_bgp_dataset = OWLOntologyDataSet(owlapi_ontology, None)
        instance = BGPDataSet.__new__(BGPDataSet)
        instance._j_bgp_dataset = j_bgp_dataset
        return instance

    def get_j_bgp_dataset(self) -> Any:
        """Return the underlying Java OWLOntologyDataSet object."""
        return self._j_bgp_dataset


class QueryExecutor:
    def __init__(self):
        if not jpype.isJVMStarted():
            from owlapy.static_funcs import startJVM

            startJVM()  # Ensure the JVM is started before creating the engine

        self._query_lock = threading.RLock()
        self._engine = jpype.JClass("org.semanticweb.sparql.OWLReasonerSPARQLEngine")()

    def execute_query(self, query: str, dataset: BGPDataSet) -> pd.DataFrame:
        """
        Execute a BGP query on the ontology.
        The query should include all the necessary prefixes and be in a valid SPARQL format.

        :param query: The BGP query string to be executed.
        :param dataset: The BGPDataSet containing the ontology and data.
        :return: A DataFrame containing SELECT results, or a one-row DataFrame with an
            ``ASK`` column containing the boolean result for ASK queries.
        """
        # noinspection PyUnresolvedReferences
        from org.apache.jena.query import QueryFactory, ResultSetFormatter

        with self._query_lock:
            try:
                j_query = QueryFactory.create(query)

                if j_query.isAskType():
                    ask_result = bool(
                        self._engine.execAsk(j_query, dataset.get_j_bgp_dataset())
                    )
                    return pd.DataFrame({"ASK": [ask_result]})

                results = self._engine.execQuery(j_query, dataset.get_j_bgp_dataset())
                array_list = ResultSetFormatter.toList(results)
                j_result_vars = results.getResultVars()
                column_names = [str(var) for var in j_result_vars]

                results_list = []
                for j_result in array_list:
                    result_dict = {}
                    for var in column_names:
                        result_dict[var] = str(j_result.get(var))
                    results_list.append(result_dict)
                return pd.DataFrame(results_list, columns=column_names)
            except (
                Exception
            ) as exc:  # noqa: BLE001 - Java execution can raise many runtime exceptions.
                raise RuntimeError(
                    f"An error occurred while executing the query: {exc}"
                ) from exc
