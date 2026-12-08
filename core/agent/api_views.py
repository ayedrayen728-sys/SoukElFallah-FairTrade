class AgentResumeView(APIView):

    permission_classes = [IsAuditorOrNationalAdmin]

    def post(self, request):

        thread_id = request.data.get("thread_id")
        approved = request.data.get("approved")
        comment = request.data.get("comment", "")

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

        execution = AgentExecution.objects.filter(
            thread_id=thread_id
        ).first()

        if execution is None:
            return Response(
                {"error": "Execution not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if execution.status != AgentExecution.Status.PENDING_REVIEW:
            return Response(
                {"error": "Execution is not waiting for review."},
                status=status.HTTP_409_CONFLICT,
            )

        user = request.user

        if (
            user.role == "REGIONAL_AUDITOR"
            and user.governorate != execution.governorate
        ):
            return Response(
                {"error": "You cannot review this execution."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            result = resume_agent(
                thread_id=thread_id,
                approved=approved,
                reviewer=user.get_username(),
                comment=comment,
            )

            final_state = result.get("final_state") or {}
            response_data = build_agent_response(result)

            execution.reviewer = user
            execution.review_approved = approved
            execution.review_comment = comment
            execution.status = get_execution_status(
                final_state,
                response_data["human_review_required"],
            )

            execution.save(
                update_fields=[
                    "reviewer",
                    "review_approved",
                    "review_comment",
                    "status",
                    "updated_at",
                ]
            )

            response_data["execution_status"] = execution.status

            return Response(
                response_data,
                status=status.HTTP_200_OK,
            )

        except Exception:
            logger.exception("Agent resume failed.")

            execution.status = AgentExecution.Status.FAILED
            execution.save(
                update_fields=["status", "updated_at"]
            )

            return Response(
                {"error": "Unable to resume agent execution."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
