from django.contrib.auth import get_user_model
from django.core.cache import cache

from rest_framework.test import APIClient

import pytest

User = get_user_model()


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        username="admin",
        email="admin@test.com",
        password="TestPass123!",
        role="admin",
        first_name="Admin",
        last_name="User",
    )


@pytest.fixture
def standard_user(db):
    return User.objects.create_user(
        username="owner", email="owner@test.com", password="TestPass123!", role="standard"
    )


@pytest.fixture
def admin_client(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    return api_client


@pytest.fixture
def standard_client(api_client, standard_user):
    api_client.force_authenticate(user=standard_user)
    return api_client
