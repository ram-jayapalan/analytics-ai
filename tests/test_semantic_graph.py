"""Tests for Semantic Layer & Business Ontology Graph.

Verifies:
1. Pydantic validation of ontology.yaml.
2. NetworkX graph construction and connectivity.
3. Accurate shortest join path calculation across tables.
4. Business term & synonym resolution to canonical entities and metrics.
5. Minimal prompt context generation.
"""

import pytest
from analytics_ai.semantic.graph import get_semantic_graph, SemanticGraph


@pytest.fixture
def graph() -> SemanticGraph:
    """Fixture providing a fresh SemanticGraph instance."""
    return get_semantic_graph()


def test_ontology_loads_correctly(graph: SemanticGraph):
    """Verifies all entities, relationships, and metrics load from YAML."""
    assert len(graph.ontology.entities) == 4
    entity_names = {e.name for e in graph.ontology.entities}
    assert entity_names == {"customers", "products", "orders", "order_items"}

    metric_names = {m.name for m in graph.ontology.metrics}
    assert "net_revenue" in metric_names
    assert "gross_revenue" in metric_names
    assert "average_order_value" in metric_names
    assert "order_count" in metric_names


def test_graph_structure_and_connectivity(graph: SemanticGraph):
    """Verifies that all entities are connected into a single graph component."""
    import networkx as nx
    assert nx.is_connected(graph.graph), "The semantic entity graph should be fully connected!"
    assert graph.graph.number_of_nodes() == 4
    assert graph.graph.number_of_edges() == 3


def test_find_direct_join_path(graph: SemanticGraph):
    """Tests direct join path between orders and customers."""
    paths = graph.find_join_path("orders", "customers")
    assert len(paths) == 1
    rel = paths[0]
    assert rel.join_condition == "orders.customer_id = customers.customer_id"


def test_find_multi_hop_join_path(graph: SemanticGraph):
    """Tests multi-hop join path: customers -> products.

    The path MUST be: customers <-> orders <-> order_items <-> products.
    """
    paths = graph.find_join_path("customers", "products")
    assert len(paths) == 3

    # Check that order_items is part of the bridge
    connected_entities = set()
    for rel in paths:
        connected_entities.add(rel.source_entity)
        connected_entities.add(rel.target_entity)

    assert connected_entities == {"customers", "orders", "order_items", "products"}


def test_resolve_terms_from_text(graph: SemanticGraph):
    """Tests mapping natural language user question to canonical metrics and entities."""
    # Test 1: "turnover" -> net_revenue, "buyers" -> customers
    query_1 = "What was the total turnover from buyers in North America?"
    metrics_1, entities_1 = graph.resolve_terms_from_text(query_1)

    assert any(m.name == "net_revenue" for m in metrics_1)
    assert any(e.name == "customers" for e in entities_1)
    # Required entities for net_revenue (orders, order_items) should also be resolved
    entity_names = {e.name for e in entities_1}
    assert "orders" in entity_names
    assert "order_items" in entity_names

    # Test 2: "average basket size" -> average_order_value
    query_2 = "Show me the average basket size by product category"
    metrics_2, entities_2 = graph.resolve_terms_from_text(query_2)
    assert any(m.name == "average_order_value" for m in metrics_2)
    assert any(e.name == "products" for e in entities_2)


def test_build_prompt_context(graph: SemanticGraph):
    """Verifies the prompt context string contains tables, metrics, and join paths."""
    metrics, entities = graph.resolve_terms_from_text("What was our sales by product category?")
    context = graph.build_prompt_context(entities=entities, metrics=metrics)

    assert "### Business Ontology Context (Ground Truth)" in context
    assert "net_revenue" in context
    assert "products" in context
    assert "order_items.product_id = products.product_id" in context
    assert "ROUND(SUM(order_items.quantity" in context
