
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from core.models import AgentExecution


User = get_user_model()


class AgentRunAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="coop_test",
            password="Test123456!",
            role="COOP_MEMBER",
            governorate="Sfax",
        )
        self.client.force_authenticate(user=self.user)

    def test_run_requires_user_request(self):
        response = self.client.post(
            "/api/v1/agent/run/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_run_rejects_invalid_telemetry(self):
        response = self.client.post(
            "/api/v1/agent/run/",
            {
                "user_request": "Analyze this lot",
                "telemetry_data": "invalid",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    @patch("core.agent.api_views.run_agent")
    def test_run_creates_execution(self, mock_run):
        def fake_run(**kwargs):
            return {
                "thread_id": kwargs["thread_id"],
                "final_state": {
                    "status": "intake_rejected",
                    "response": "More data required",
                },
            }

        mock_run.side_effect = fake_run

        response = self.client.post(
            "/api/v1/agent/run/",
            {
                "user_request": "Analyze this lot",
                "lot_code": "LOT-001",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            AgentExecution.objects.filter(
                owner=self.user,
                lot_code="LOT-001",
                status=AgentExecution.Status.NEEDS_DATA,
            ).exists()
        )


class AgentStatusAPITests(APITestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner_test",
            password="Test123456!",
            role="COOP_MEMBER",
            governorate="Sfax",
        )

        self.other_user = User.objects.create_user(
            username="other_test",
            password="Test123456!",
            role="COOP_MEMBER",
            governorate="Sfax",
        )

        self.execution = AgentExecution.objects.create(
            thread_id="test-thread-001",
            owner=self.owner,
            governorate="Sfax",
            lot_code="LOT-001",
            status=AgentExecution.Status.RUNNING,
        )

    def test_owner_can_access_execution_status(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.get(
            "/api/v1/agent/status/",
            {"thread_id": self.execution.thread_id},
        )

        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_access_execution(self):
        self.client.force_authenticate(user=self.other_user)

        response = self.client.get(
            "/api/v1/agent/status/",
            {"thread_id": self.execution.thread_id},
        )

        self.assertEqual(response.status_code, 403)

    def test_missing_execution_returns_404(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.get(
            "/api/v1/agent/status/",
            {"thread_id": "unknown-thread"},
        )

        self.assertEqual(response.status_code, 404)


class AgentResumeAPITests(APITestCase):

    def setUp(self):
        self.auditor = User.objects.create_user(
            username="auditor_test",
            password="Test123456!",
            role="REGIONAL_AUDITOR",
            governorate="Sfax",
        )

        self.member = User.objects.create_user(
            username="member_test",
            password="Test123456!",
            role="COOP_MEMBER",
            governorate="Sfax",
        )

        self.execution = AgentExecution.objects.create(
            thread_id="review-thread-001",
            owner=self.member,
            governorate="Sfax",
            lot_code="LOT-002",
            status=AgentExecution.Status.PENDING_REVIEW,
        )

    def test_coop_member_cannot_resume_execution(self):
        self.client.force_authenticate(user=self.member)

        response = self.client.post(
            "/api/v1/agent/resume/",
            {
                "thread_id": self.execution.thread_id,
                "approved": True,
                "comment": "Approved",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_auditor_cannot_review_another_governorate(self):
        self.auditor.governorate = "Tunis"
        self.auditor.save()

        self.client.force_authenticate(user=self.auditor)

        response = self.client.post(
            "/api/v1/agent/resume/",
            {
                "thread_id": self.execution.thread_id,
                "approved": True,
                "comment": "Approved",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_resume_rejects_non_boolean_approval(self):
        self.client.force_authenticate(user=self.auditor)

        response = self.client.post(
            "/api/v1/agent/resume/",
            {
                "thread_id": self.execution.thread_id,
                "approved": "yes",
                "comment": "Review",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    @patch("core.agent.api_views.resume_agent")
    def test_auditor_can_resume_execution(self, mock_resume):
        mock_resume.return_value = {
            "thread_id": self.execution.thread_id,
            "final_state": {
                "status": "intake_rejected",
                "response": "More data required",
            },
        }

        self.client.force_authenticate(user=self.auditor)

        response = self.client.post(
            "/api/v1/agent/resume/",
            {
                "thread_id": self.execution.thread_id,
                "approved": True,
                "comment": "Approved",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.execution.refresh_from_db()

        self.assertEqual(self.execution.reviewer, self.auditor)
        self.assertTrue(self.execution.review_approved)
        self.assertEqual(
            self.execution.status,
            AgentExecution.Status.NEEDS_DATA,
        )
