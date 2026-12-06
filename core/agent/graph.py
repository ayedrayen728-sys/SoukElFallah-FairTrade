
from langgraph.graph import StateGraph, START, END

from core.agent.state import AgentState

from core.agent.nodes import (
    intake_node,
    llm_analysis_node,
    mcp_context_node,
    ml_verification_node,
    policy_gate_node,
    human_review_node,
    zk_prover_node,
    blockchain_execution_node,
)


# 1. Routing after Intake
def route_after_intake(state: AgentState) -> str:
    if state.get("status") == "intake_completed":
        return "continue"

    return "stop"


# 2. Routing after LLM Analysis
def route_after_llm(state: AgentState) -> str:
    if state.get("status") == "llm_completed":
        return "mcp"

    return "stop"


# 3. Routing after MCP Context
def route_after_mcp(state: AgentState) -> str:
    context = state.get("context") or {}
    mcp = context.get("mcp") or {}

    if state.get("status") != "mcp_completed":
        return "stop"

    if mcp.get("mcp_status") != "COMPLETED":
        return "stop"

    # If a specific lot was requested, it must exist.
    if state.get("lot_code") and mcp.get("lot_found") is False:
        return "stop"

    return "continue"


# 4. Routing after ML Verification
def route_after_ml(state: AgentState) -> str:
    ml_result = state.get("ml_result") or {}

    if ml_result.get("error"):
        return "stop"

    if state.get("status") in (
        "ml_completed",
        "ml_anomaly_detected",
    ):
        return "continue"

    return "stop"


# 5. Routing after Policy Gate
def route_after_policy(state: AgentState) -> str:
    policy_result = state.get("policy_result") or {}

    decision = policy_result.get("decision")

    if decision == "APPROVED":
        return "zk"

    if decision == "REVIEW":
        return "human_review"

    return "stop"


# 6. Routing after Human Review
def route_after_human_review(state: AgentState) -> str:
    human_review = state.get("human_review") or {}

    if human_review.get("approved") is True:
        return "zk"

    return "stop"


# 7. Routing after ZK Verification
def route_after_zk(state: AgentState) -> str:
    zk_result = state.get("zk_result") or {}

    if (
        zk_result.get("status") == "VERIFIED"
        and zk_result.get("proof_verified") is True
    ):
        return "blockchain"

    return "stop"


def build_agent_graph(checkpointer=None):
    """
    Builds the complete SoukElFallah LangGraph workflow
    with error handling, human review and checkpointing.
    """

    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("intake", intake_node)
    builder.add_node("llm_analysis", llm_analysis_node)
    builder.add_node("mcp_context", mcp_context_node)
    builder.add_node("ml_verification", ml_verification_node)
    builder.add_node("policy_gate", policy_gate_node)
    builder.add_node("human_review", human_review_node)
    builder.add_node("zk_prover", zk_prover_node)
    builder.add_node("blockchain_execution", blockchain_execution_node)

    # Starting point
    builder.add_edge(START, "intake")

    # Intake -> LLM
    builder.add_conditional_edges(
        "intake",
        route_after_intake,
        {
            "continue": "llm_analysis",
            "stop": END,
        },
    )

    # LLM -> MCP
    builder.add_conditional_edges(
        "llm_analysis",
        route_after_llm,
        {
            "mcp": "mcp_context",
            "stop": END,
        },
    )

    # MCP -> ML
    builder.add_conditional_edges(
        "mcp_context",
        route_after_mcp,
        {
            "continue": "ml_verification",
            "stop": END,
        },
    )

    # ML -> Policy Gate
    builder.add_conditional_edges(
        "ml_verification",
        route_after_ml,
        {
            "continue": "policy_gate",
            "stop": END,
        },
    )

    # Policy Gate -> ZK or Human Review
    builder.add_conditional_edges(
        "policy_gate",
        route_after_policy,
        {
            "zk": "zk_prover",
            "human_review": "human_review",
            "stop": END,
        },
    )

    # Human Review -> ZK or END
    builder.add_conditional_edges(
        "human_review",
        route_after_human_review,
        {
            "zk": "zk_prover",
            "stop": END,
        },
    )

    # ZK -> Blockchain
    builder.add_conditional_edges(
        "zk_prover",
        route_after_zk,
        {
            "blockchain": "blockchain_execution",
            "stop": END,
        },
    )

    # Final transition
    builder.add_edge("blockchain_execution", END)

    return builder.compile(checkpointer=checkpointer)
