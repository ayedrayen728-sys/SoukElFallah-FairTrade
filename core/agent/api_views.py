
import logging

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from uuid import uuid4
from core.models import AgentExecution

from core.permissions import (
    IsStakeholder,
    IsAuditorOrNationalAdmin,
)

from core.agent.runner import (
    run_agent,
    resume_agent,
)


logger = logging.getLogger(__name__)


ALLOWED_INPUTS = {
    "product",
    "lot_code",
    "origin",
    "producer",
    "cooperative",
    "acidity",
    "humidity",
    "producer_price",
    "wholesale_price",
    "current_price",
    "previous_price",
    "retention_days",
    "shortage_detected",
    "margin_percent",
    "telemetry_data",
    "telemetry_source",
}



def get_execution_status(final_state, human_review_required=False):
    """
    Maps LangGraph results to Django execution statuses.
    """

    if human_review_required:
        return AgentExecution.Status.PENDING_REVIEW

    workflow_status = final_state.get("status", "")

    # Rejected operations
    if workflow_status in (
        "policy_blocked",
        "policy_rejected",
        "human_rejected",
    ):
        return AgentExecution.Status.REJECTED

    # Failed operations
    if (
        workflow_status.endswith("_failed")
        or workflow_status in ("zk_invalid",)
    ):
        return AgentExecution.Status.FAILED

    # Missing information
    if workflow_status in (
        "intake_rejected",
        "llm_needs_clarification",
        "mcp_needs_data",
        "policy_needs_data",
        "zk_skipped",
    ):
        return AgentExecution.Status.NEEDS_DATA

    # External integration pending
    if workflow_status in (
        "zk_pending",
        "zk_verified",
    ):
        return AgentExecution.Status.WAITING_INTEGRATION

    # Successful blockchain transaction
    blockchain = final_state.get("blockchain_result") or {}

    if workflow_status == "blockchain_completed":
        if blockchain.get("success") is True:
            return AgentExecution.Status.COMPLETED

        return AgentExecution.Status.FAILED

    return AgentExecution.Status.RUNNING

def build_agent_response(result):
    """
    Builds a safe API response.
    Private ZK inputs are never returned.
    """

    final_state = result.get("final_state") or {}

    interrupts = final_state.get("__interrupt__") or ()
    review_requests = []

    for item in interrupts:
        value = getattr(item, "value", {})

        if isinstance(value, dict):
            review_requests.append({
                "id": getattr(item, "id", None),
                "type": value.get("type"),
                "message": value.get("message"),
                "choices": value.get("choices"),
            })

    context = final_state.get("context") or {}
    mcp = context.get("mcp") or {}

    ml = final_state.get("ml_result") or {}
    policy = final_state.get("policy_result") or {}
    blockchain = final_state.get("blockchain_result") or {}

    return {
        "thread_id": result.get("thread_id"),
        "status": final_state.get("status"),
        "response": final_state.get("response"),

        "mcp_status": mcp.get("mcp_status"),

        "ml_result": {
            "anomalies_detected": ml.get("anomalies_detected"),
            "total_observations": ml.get("total_observations"),
        },

        "policy_result": {
            "decision": policy.get("decision"),
            "reasons": policy.get("reasons", []),
        },

        "human_review_required": bool(review_requests),
        "review_requests": review_requests,

        "blockchain_result": {
            "success": blockchain.get("success"),
            "transaction_hash": blockchain.get("transaction_hash"),
            "block_number": blockchain.get("block_number"),
        },
    }



class AgentRunView(APIView):
    """
    Starts an agricultural analysis and tracks its execution.
    """

    permission_classes = [IsStakeholder]

    def post(self, request):

        user_request = request.data.get("user_request")

        if not isinstance(user_request, str) or not user_request.strip():
            return Response(
                {"error": "user_request is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        inputs = {
            key: request.data[key]
            for key in ALLOWED_INPUTS
            if key in request.data
        }

        telemetry = inputs.get("telemetry_data")

        if telemetry is not None:
            if (
                not isinstance(telemetry, list)
                or not all(isinstance(item, dict) for item in telemetry)
            ):
                return Response(
                    {"error": "telemetry_data must be a list of objects."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Create a unique execution ID
        thread_id = str(uuid4())

        # Register execution before starting LangGraph
        try:
            execution = AgentExecution.objects.create(
                thread_id=thread_id,
                owner=request.user,
                governorate=request.user.governorate,
                lot_code=inputs.get("lot_code", ""),
                status=AgentExecution.Status.RUNNING,
            )

        except Exception:
            logger.exception("Could not create AgentExecution.")

            return Response(
                {"error": "Unable to register agent execution."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            # Start the LangGraph workflow
            result = run_agent(
                user_request=user_request.strip(),
                thread_id=thread_id,
                **inputs,
            )

            final_state = result.get("final_state") or {}

            response_data = build_agent_response(result)

            # Update execution status
            execution.status = get_execution_status(
                final_state,
                response_data["human_review_required"],
            )

            execution.save(
                update_fields=["status", "updated_at"]
            )

            response_status = (
                status.HTTP_202_ACCEPTED
                if response_data["human_review_required"]
                else status.HTTP_200_OK
            )

            return Response(
                response_data,
                status=response_status,
            )

        except Exception:
            logger.exception("Agent execution failed.")

            execution.status = AgentExecution.Status.FAILED
            execution.save(
                update_fields=["status", "updated_at"]
            )

            return Response(
                {
                    "thread_id": thread_id,
                    "error": "Agent execution failed. Check server logs.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class AgentStatusView(APIView):
    """
    Returns the status of an agricultural agent execution.
    """

    permission_classes = [IsStakeholder]

    def get(self, request):

        thread_id = request.query_params.get("thread_id")

        if not thread_id:
            return Response(
                {"error": "thread_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        execution = AgentExecution.objects.filter(
            thread_id=thread_id
        ).select_related("owner", "reviewer").first()

        if execution is None:
            return Response(
                {"error": "Execution not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        user = request.user

        is_owner = execution.owner_id == user.id
        is_admin = user.role == "NATIONAL_ADMIN"

        is_regional_auditor = (
            user.role == "REGIONAL_AUDITOR"
            and user.governorate == execution.governorate
        )

        if not (is_owner or is_admin or is_regional_auditor):
            return Response(
                {"error": "You cannot access this execution."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            {
                "thread_id": execution.thread_id,
                "lot_code": execution.lot_code,
                "status": execution.status,
                "governorate": execution.governorate,
                "reviewer": (
                    execution.reviewer.get_username()
                    if execution.reviewer else None
                ),
                "review_approved": execution.review_approved,
                "created_at": execution.created_at,
                "updated_at": execution.updated_at,
            },
            status=status.HTTP_200_OK,
        )

class AgentResumeView(APIView):
    """
    Resumes a LangGraph execution after human review.
    Only regional auditors and national administrators
    can approve or reject an execution.
    """

    permission_classes = [IsAuditorOrNationalAdmin]

    def post(self, request):

        thread_id = request.data.get("thread_id")
        approved = request.data.get("approved")
        comment = request.data.get("comment", "")

        # 1. Validate request
        if not isinstance(thread_id, str) or not thread_id.strip():
            return Response(
                {"error": "thread_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(approved, bool):
            return Response(
                {"error": "approved must be a boolean."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(comment, str):
            return Response(
                {"error": "comment must be a string."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Retrieve execution
        execution = AgentExecution.objects.filter(
            thread_id=thread_id
        ).select_related("owner", "reviewer").first()

        if execution is None:
            return Response(
                {"error": "Execution not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 3. Check regional authorization
        user = request.user

        if (
            user.role == "REGIONAL_AUDITOR"
            and user.governorate != execution.governorate
        ):
            return Response(
                {"error": "You cannot review another governorate's execution."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # 4. Only pending executions can be reviewed
        if execution.status != AgentExecution.Status.PENDING_REVIEW:
            return Response(
                {
                    "error": "This execution is not waiting for human review.",
                    "current_status": execution.status,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # 5. Resume LangGraph workflow
            result = resume_agent(
                thread_id=thread_id,
                approved=approved,
                reviewer=user.get_username(),
                comment=comment,
            )

            final_state = result.get("final_state") or {}

            response_data = build_agent_response(result)

            # 6. Update execution record
            execution.review_approved = approved
            execution.review_comment = comment
            execution.reviewer = user

            execution.status = get_execution_status(
                final_state,
                response_data["human_review_required"],
            )

            execution.save(
                update_fields=[
                    "review_approved",
                    "review_comment",
                    "reviewer",
                    "status",
                    "updated_at",
                ]
            )

            response_status = (
                status.HTTP_202_ACCEPTED
                if response_data["human_review_required"]
                else status.HTTP_200_OK
            )

            return Response(
                response_data,
                status=response_status,
            )

        except Exception:
            logger.exception(
                "Failed to resume LangGraph execution."
            )

            return Response(
                {
                    "thread_id": thread_id,
                    "error": "Unable to resume agent execution. Check server logs.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
