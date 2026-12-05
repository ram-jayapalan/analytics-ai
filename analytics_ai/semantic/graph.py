"""Semantic Graph Engine using NetworkX and PyYAML.

Loads the business ontology, models tables as nodes and valid foreign-key
relationships as edges, computes shortest join paths, resolves synonyms,
and generates minimal prompt context for Text-to-SQL generation.
"""

import re
from pathlib import Path

import networkx as nx
import yaml

from analytics_ai.config import settings
from analytics_ai.semantic.models import (
    Entity,
    Metric,
    OntologyDefinition,
    Relationship,
)


class SemanticGraph:
    """Graph-based semantic and ontology authority for analytics."""

    def __init__(self, ontology_path: Path | str | None = None) -> None:
        if ontology_path is None:
            self.ontology_path = settings.project_root / "analytics_ai" / "semantic" / "ontology.yaml"
        else:
            self.ontology_path = Path(ontology_path)

        self.ontology = self._load_ontology()
        self.graph = self._build_graph()

    def _load_ontology(self) -> OntologyDefinition:
        """Loads and parses the YAML ontology using Pydantic."""
        if not self.ontology_path.exists():
            raise FileNotFoundError(f"Ontology file not found at: {self.ontology_path}")

        with open(self.ontology_path, "r", encoding="utf-8") as f:
            raw_data = yaml.safe_load(f)

        return OntologyDefinition.model_validate(raw_data)

    def _build_graph(self) -> nx.Graph:
        """Constructs an undirected NetworkX graph with entities as nodes and joins as edges."""
        g = nx.Graph()

        # Add entity nodes
        for entity in self.ontology.entities:
            g.add_node(
                entity.name,
                table=entity.table,
                description=entity.description,
                primary_key=entity.primary_key,
                attributes={attr.name: attr for attr in entity.attributes},
            )

        # Add relationship edges
        for rel in self.ontology.relationships:
            g.add_edge(
                rel.source_entity,
                rel.target_entity,
                relationship=rel,
                join_condition=rel.join_condition,
                join_type=rel.join_type,
            )

        return g

    def get_entity(self, name: str) -> Entity | None:
        """Finds an entity by canonical name or table name."""
        for entity in self.ontology.entities:
            if entity.name == name or entity.table == name:
                return entity
        return None

    def get_metric(self, name: str) -> Metric | None:
        """Finds a metric by name or synonym."""
        name_lower = name.lower()
        for metric in self.ontology.metrics:
            if metric.name.lower() == name_lower:
                return metric
            if any(syn.lower() == name_lower for syn in metric.synonyms):
                return metric
        return None

    def find_join_path(self, source: str, target: str) -> list[Relationship]:
        """Finds the shortest sequence of relationships to join two entities.

        Args:
            source: Starting entity name (e.g., 'customers')
            target: Destination entity name (e.g., 'products')

        Returns:
            List of Relationship objects describing each hop in the join path.
        """
        if source not in self.graph or target not in self.graph:
            raise ValueError(f"Entity '{source}' or '{target}' not present in ontology graph.")

        if source == target:
            return []

        # Find shortest path using Dijkstra / BFS
        node_path: list[str] = nx.shortest_path(self.graph, source=source, target=target)

        relationships: list[Relationship] = []
        for i in range(len(node_path) - 1):
            u, v = node_path[i], node_path[i + 1]
            edge_data = self.graph.get_edge_data(u, v)
            rel: Relationship = edge_data["relationship"]
            relationships.append(rel)

        return relationships

    def resolve_join_paths_for_entities(self, entities: list[str]) -> list[Relationship]:
        """Finds the minimal spanning tree / set of joins connecting all requested entities.

        Args:
            entities: List of entity names that need to be queried together.

        Returns:
            Deduplicated list of Relationship hops to connect all entities.
        """
        if len(entities) <= 1:
            return []

        # Pick first entity as anchor and connect others to it
        anchor = entities[0]
        used_relationships: list[Relationship] = []
        seen_edges = set()

        for other in entities[1:]:
            path_rels = self.find_join_path(anchor, other)
            for rel in path_rels:
                edge_key = tuple(sorted([rel.source_entity, rel.target_entity]))
                if edge_key not in seen_edges:
                    seen_edges.add(edge_key)
                    used_relationships.append(rel)

        return used_relationships

    def resolve_terms_from_text(self, text: str) -> tuple[list[Metric], list[Entity]]:
        """Scans user query text and identifies matched metrics and entities using synonyms.

        Args:
            text: Raw natural language query from user.

        Returns:
            tuple of (matched_metrics, matched_entities)
        """
        text_lower = text.lower()
        matched_metrics: list[Metric] = []
        matched_entities: list[Entity] = []

        # 1. Match Metrics by name, synonyms, and global synonyms
        for metric in self.ontology.metrics:
            terms = [metric.name.lower()] + [s.lower() for s in metric.synonyms]
            for term in terms:
                # Word boundary regex match to prevent substring false-positives
                pattern = r"\b" + re.escape(term) + r"\b"
                if re.search(pattern, text_lower):
                    if metric not in matched_metrics:
                        matched_metrics.append(metric)
                    break

        # Check global synonyms for metrics
        for syn, target in self.ontology.global_synonyms.items():
            pattern = r"\b" + re.escape(syn) + r"\b"
            if re.search(pattern, text_lower):
                metric = self.get_metric(target)
                if metric and metric not in matched_metrics:
                    matched_metrics.append(metric)

        # 2. Match Entities by name, synonyms, global synonyms, AND attribute names/synonyms
        for entity in self.ontology.entities:
            terms = [entity.name.lower(), entity.table.lower()] + [s.lower() for s in entity.synonyms]
            # Include attribute names and attribute synonyms (e.g. 'category', 'region', 'segment')
            for attr in entity.attributes:
                terms.append(attr.name.lower())
                terms.extend([s.lower() for s in attr.synonyms])

            # Also singular/plural forms of entity name (e.g. product vs products)
            if entity.name.endswith("s"):
                terms.append(entity.name[:-1].lower())

            for term in terms:
                pattern = r"\b" + re.escape(term) + r"\b"
                if re.search(pattern, text_lower):
                    if entity not in matched_entities:
                        matched_entities.append(entity)
                    break

        # Check global synonyms for entities
        for syn, target in self.ontology.global_synonyms.items():
            pattern = r"\b" + re.escape(syn) + r"\b"
            if re.search(pattern, text_lower):
                entity = self.get_entity(target)
                if entity and entity not in matched_entities:
                    matched_entities.append(entity)

        # Also add required entities for any matched metrics
        for metric in matched_metrics:
            for ent_name in metric.required_entities:
                ent = self.get_entity(ent_name)
                if ent and ent not in matched_entities:
                    matched_entities.append(ent)

        return matched_metrics, matched_entities

    def build_prompt_context(self, entities: list[Entity], metrics: list[Metric]) -> str:
        """Builds a concise, structured markdown context for the LLM prompt.

        Contains only the relevant entities, column definitions, canonical metric formulas,
        and precise join conditions.
        """
        lines: list[str] = ["### Business Ontology Context (Ground Truth)"]

        # Entities and attributes
        lines.append("\n#### Relevant Tables & Columns:")
        for entity in entities:
            lines.append(f"- **`{entity.table}`** ({entity.description}):")
            for attr in entity.attributes:
                pk_str = " [PRIMARY KEY]" if attr.primary_key else ""
                lines.append(f"  • `{attr.name}` ({attr.data_type}){pk_str}: {attr.description}")

        # Metrics
        if metrics:
            lines.append("\n#### Approved Business Metrics:")
            for metric in metrics:
                lines.append(f"- **{metric.name}**:")
                lines.append(f"  • Description: {metric.description}")
                lines.append(f"  • SQL Expression: `{metric.formula}`")
                if metric.default_filter:
                    lines.append(f"  • Default Filter: `{metric.default_filter}`")

        # Join Paths
        entity_names = [e.name for e in entities]
        relationships = self.resolve_join_paths_for_entities(entity_names)
        if relationships:
            lines.append("\n#### Approved Join Paths:")
            for rel in relationships:
                lines.append(f"- `{rel.source_entity}` JOIN `{rel.target_entity}` ON `{rel.join_condition}`")

        return "\n".join(lines)


# Singleton instance helper
_semantic_graph_instance: SemanticGraph | None = None


def get_semantic_graph(ontology_path: Path | str | None = None) -> SemanticGraph:
    """Returns a singleton or configured instance of SemanticGraph."""
    global _semantic_graph_instance
    if _semantic_graph_instance is None or ontology_path is not None:
        _semantic_graph_instance = SemanticGraph(ontology_path=ontology_path)
    return _semantic_graph_instance
