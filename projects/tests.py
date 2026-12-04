import os
from unittest import mock

from django.db import transaction
from django.test import TestCase

from backend_portafolio_2 import revalidation

from .models import Projects

ENV = {
    "FRONTEND_REVALIDATE_URL": "https://frontend.example/api/revalidate",
    "REVALIDATE_SECRET": "test-secret",
}


@mock.patch.object(revalidation, "_run_in_background", lambda func: func())
@mock.patch("backend_portafolio_2.revalidation.requests.post")
class ProjectsRevalidationTests(TestCase):
    def setUp(self):
        revalidation._pending_tags().clear()

    def assert_called_with_projects_tag(self, post):
        post.assert_called_once_with(
            ENV["FRONTEND_REVALIDATE_URL"],
            json={"tag": "projects"},
            headers={"x-revalidate-secret": ENV["REVALIDATE_SECRET"]},
            timeout=revalidation.REQUEST_TIMEOUT_SECONDS,
        )

    @mock.patch.dict(os.environ, ENV)
    def test_save_triggers_projects_revalidation(self, post):
        post.return_value.status_code = 200
        with self.captureOnCommitCallbacks(execute=True):
            Projects.objects.create(name="Demo", description="d")
        self.assert_called_with_projects_tag(post)

    @mock.patch.dict(os.environ, ENV)
    def test_delete_triggers_projects_revalidation(self, post):
        post.return_value.status_code = 200
        project = Projects.objects.create(name="Demo", description="d")
        revalidation._pending_tags().clear()
        with self.captureOnCommitCallbacks(execute=True):
            project.delete()
        self.assert_called_with_projects_tag(post)

    @mock.patch.dict(os.environ, ENV)
    def test_several_saves_in_one_transaction_send_one_request(self, post):
        post.return_value.status_code = 200
        with self.captureOnCommitCallbacks(execute=True):
            with transaction.atomic():
                for i in range(5):
                    Projects.objects.create(name=f"P{i}", description="d")
        self.assert_called_with_projects_tag(post)

    @mock.patch.dict(os.environ, ENV)
    def test_request_errors_do_not_break_save(self, post):
        post.side_effect = Exception("boom")
        with self.assertLogs("backend_portafolio_2.revalidation", "ERROR"):
            with self.captureOnCommitCallbacks(execute=True):
                Projects.objects.create(name="Demo", description="d")
        self.assertEqual(Projects.objects.count(), 1)

    @mock.patch.dict(os.environ, {"FRONTEND_REVALIDATE_URL": "", "REVALIDATE_SECRET": ""})
    def test_does_nothing_without_env_vars(self, post):
        with self.captureOnCommitCallbacks(execute=True):
            Projects.objects.create(name="Demo", description="d")
        post.assert_not_called()
