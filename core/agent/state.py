
from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """Shared state used by the SoukElFallah LangGraph agent."""

    # Initial request
    user_request: str

    # Agricultural lot information
    lot_code: str
    product: str
    origin: str
    producer: str
    cooperative: str

    # Quality measurements
    acidity: float
    humidity: float

    # Agricultural prices and stock
    producer_price: float
    wholesale_price: float
    current_price: float
    previous_price: float
    retention_days: int
    shortage_detected: bool
    margin_percent: float

    # Agricultural telemetry
    telemetry_data: list[dict[str, Any]]
    telemetry_source: str

    # Results produced by the nodes
    llm_analysis: dict[str, Any]
    context: dict[str, Any]
    ml_result: dict[str, Any]
    policy_result: dict[str, Any]
    zk_result: dict[str, Any]
    zk_request: dict[str, Any]
    blockchain_result: dict[str, Any]
    human_review: dict[str, Any]

    # Final execution information
    status: str
    response: str
    error: str
