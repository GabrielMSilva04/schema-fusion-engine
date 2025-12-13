"""API models package for SchemaFusion Engine."""

from src.api.models.models import (
    BatchMatchRequest,
    BatchMatchResponse,
    CreateViewRequest,
    FusionViewListResponse,
    FusionViewResponse,
    MatchRequest,
    MatchResponse,
    QueryRequest,
    QueryResponse,
    ViewResponse,
)
from src.api.models.models_connectors import (
    ConnectorConfigResponse,
    ConnectorInfo,
    ConnectorListResponse,
    ConnectorResponse,
    EnableConnectorRequest,
    UpdateConnectorRequest,
)
from src.api.models.models_multi_source import (
    MultiSourceMatchRequest,
    MultiSourceMatchResponse,
    MultiSourceViewRequest,
)
from src.api.models.models_star_schema import (
    CreateStarSchemaRequest,
    DimensionAttribute,
    DimensionDefinition,
    FactTableDefinition,
    MeasureDefinition,
    StarSchemaDefinition,
    StarSchemaListResponse,
    StarSchemaQueryRequest,
    StarSchemaResponse,
)

__all__ = [
    # Core models
    "QueryRequest",
    "QueryResponse",
    "MatchRequest",
    "MatchResponse",
    "BatchMatchRequest",
    "BatchMatchResponse",
    "CreateViewRequest",
    "ViewResponse",
    "FusionViewListResponse",
    "FusionViewResponse",
    # Multi-source models
    "MultiSourceViewRequest",
    "MultiSourceMatchRequest",
    "MultiSourceMatchResponse",
    # Star schema models
    "MeasureDefinition",
    "DimensionAttribute",
    "DimensionDefinition",
    "FactTableDefinition",
    "StarSchemaDefinition",
    "CreateStarSchemaRequest",
    "StarSchemaQueryRequest",
    "StarSchemaResponse",
    "StarSchemaListResponse",
    # Connector models
    "ConnectorInfo",
    "ConnectorListResponse",
    "ConnectorConfigResponse",
    "ConnectorResponse",
    "EnableConnectorRequest",
    "UpdateConnectorRequest",
]
