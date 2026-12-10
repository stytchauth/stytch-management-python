"""Tests for how path parameters are placed into request URLs."""

import unittest
from unittest import mock

import requests

from stytch_management import Client
from stytch_management.errors import ClientError
from stytch_management.models.emailtemplates import TemplateType
from stytch_management.paths import encode_path_param


class _Sent(Exception):
    pass


class TestPathEncoding(unittest.TestCase):
    def setUp(self):
        self.client = Client(
            workspace_key_id="workspace-test-123",
            workspace_key_secret="secret-test-456",
            base_url="https://management.example.com/",
        )
        self.urls = []

        def record(_session, url, **_kwargs):
            self.urls.append(url)
            raise _Sent()

        for method in ("get", "post", "put", "patch", "delete"):
            patcher = mock.patch.object(
                requests.Session, method, autospec=True, side_effect=record
            )
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_encodes_special_characters(self):
        with self.assertRaises(_Sent):
            self.client.secrets.get(
                project_slug="project-test",
                environment_slug="test",
                secret_id="secret a\"b'c<d>e&f%g",
            )
        self.assertEqual(
            self.urls,
            [
                "https://management.example.com/pwa/v3/projects/project-test/environments/test/secrets/"
                "secret%20a%22b%27c%3Cd%3Ee%26f%25g"
            ],
        )

    def test_encodes_enum_values(self):
        self.assertEqual(encode_path_param(TemplateType.LOGIN), "LOGIN")

    def test_substitutes_each_parameter_once(self):
        with self.assertRaises(_Sent):
            self.client.secrets.get(
                project_slug="${environment_slug}",
                environment_slug="test",
                secret_id="secret-test",
            )
        self.assertEqual(
            self.urls,
            [
                "https://management.example.com/pwa/v3/projects/%24%7Benvironment_slug%7D/environments/test/secrets/"
                "secret-test"
            ],
        )

    def test_rejects_values_that_change_the_route(self):
        for value in ["..", ".", "a/b", "a/../b", "%2e%2e", "a?b", "a#b", "a\\b"]:
            with self.subTest(value=value):
                with self.assertRaises(ClientError):
                    self.client.secrets.delete(
                        project_slug="project-test",
                        environment_slug="test",
                        secret_id=value,
                    )
                with self.assertRaises(ClientError):
                    self.client.secrets.get(
                        project_slug=value,
                        environment_slug="test",
                        secret_id="secret-test",
                    )
        self.assertEqual(self.urls, [])


if __name__ == "__main__":
    unittest.main()
