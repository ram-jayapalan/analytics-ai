"""Semantic Layer & Ontology Data Models using Pydantic v2.

Defines schemas for business entities, attributes, metrics, relationships,
and global synonym maps.
"""

from typing import Literal

from pydantic import BaseModel, Field


class Attribute(BaseModel):
    """Represents a column / attribute of an entity."""
    name: str = Field(..., description="Physical column name in the database table.")
    data_type: str = Field(..., description="Data type (e.g., INTEGER, VARCHAR, DATE, DECIMAL).")
    description: str = Field(..., description="Business explanation of this attribute.")
    primary_key: bool = Field(default=False, description="Whether this column is the primary key.")
    synonyms: list[str] = Field(default_factory=list, description="Alternative names for this attribute.")


class Entity(BaseModel):
    """Represents a business entity / physical table."""
    name: str = Field(..., description="Canonical entity name (e.g., 'customers').")
    table: str = Field(..., description="Physical table name in DuckDB.")
    description: str = Field(..., description="Business explanation of what this entity represents.")
    primary_key: str = Field(..., description="Primary key column name.")
    attributes: list[Attribute] = Field(..., description="Attributes belonging to this entity.")
    synonyms: list[str] = Field(default_factory=list, description="Synonyms for this entity.")


class Relationship(BaseModel):
    """Represents a join relationship between two entities."""
    source_entity: str = Field(..., description="Source entity name.")
    target_entity: str = Field(..., description="Target entity name.")
    join_type: Literal["INNER", "LEFT", "RIGHT", "FULL"] = Field(
        default="INNER", description="Recommended SQL join type."
    )
    join_condition: str = Field(..., description="SQL ON condition, e.g., 'orders.customer_id = customers.customer_id'.")
    cardinality: Literal["one_to_one", "one_to_many", "many_to_one", "many_to_many"] = Field(
        default="one_to_many", description="Relational cardinality."
    )
    description: str = Field(default="", description="Business context for this relationship.")


class Metric(BaseModel):
    """Represents a standardized business metric."""
    name: str = Field(..., description="Canonical metric name (e.g., 'net_revenue').")
    description: str = Field(..., description="Business definition of what the metric calculates.")
    formula: str = Field(..., description="Canonical SQL formula or aggregation expression.")
    required_entities: list[str] = Field(..., description="List of entity names required to calculate this metric.")
    default_filter: str | None = Field(default=None, description="Default WHERE condition (e.g., 'orders.status = \"completed\"').")
    synonyms: list[str] = Field(default_factory=list, description="Alternative phrases or business terms.")


class OntologyDefinition(BaseModel):
    """Root container for the entire business ontology."""
    version: str = Field(default="1.0.0")
    description: str = Field(default="")
    entities: list[Entity] = Field(default_factory=list)
    relationships: list[Relationship] = Field(default_factory=list)
    metrics: list[Metric] = Field(default_factory=list)
    global_synonyms: dict[str, str] = Field(
        default_factory=dict,
        description="Global dictionary mapping colloquial terms to canonical entity or metric names."
    )
