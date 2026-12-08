from datetime import timedelta

from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

pytestmark = pytest.mark.django_db


def test_a_session_can_be_renewed_for_thirty_days():
    get_user_model().objects.create_user(username="me", password="longpassword")
    token = (
        APIClient()
        .post("/api/v1/auth/login/", {"username": "me", "password": "longpassword"})
        .data["refresh"]
    )
    claims = RefreshToken(token)
    assert timedelta(seconds=claims["exp"] - claims["iat"]) == timedelta(days=30)
