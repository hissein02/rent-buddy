from django.urls import reverse

import pytest


@pytest.mark.django_db
class TestLoginView:
    def test_login_success(self, api_client, admin_user):
        url = reverse("auth-login")
        resp = api_client.post(url, {"username": "admin", "password": "TestPass123!"})
        assert resp.status_code == 200
        assert "access" in resp.data
        assert "refresh" in resp.data

    def test_login_wrong_password(self, api_client, admin_user):
        url = reverse("auth-login")
        resp = api_client.post(url, {"username": "admin", "password": "wrong"})
        assert resp.status_code == 401

    def test_me_requires_auth(self, api_client):
        url = reverse("auth-me")
        resp = api_client.get(url)
        assert resp.status_code == 401

    def test_me_returns_user(self, admin_client, admin_user):
        url = reverse("auth-me")
        resp = admin_client.get(url)
        assert resp.status_code == 200
        assert resp.data["username"] == "admin"
        assert resp.data["role"] == "admin"
