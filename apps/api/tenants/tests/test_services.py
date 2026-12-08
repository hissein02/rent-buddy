from datetime import date, timedelta

import pytest

from tenants.models import LeaseStatus
from tenants.services import activate_lease, get_next_invoice_period_start, terminate_lease
from tenants.tests.factories import LeaseFactory, UserFactory


@pytest.mark.django_db
class TestActivateLease:
    def test_activates_draft_lease(self):
        actor = UserFactory()
        lease = LeaseFactory(status=LeaseStatus.DRAFT, start_date=date.today())
        activate_lease(lease, actor)
        lease.refresh_from_db()
        assert lease.status == LeaseStatus.ACTIVE

    def test_cannot_activate_already_active(self):
        actor = UserFactory()
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=date.today())
        with pytest.raises(ValueError):
            activate_lease(lease, actor)


@pytest.mark.django_db
class TestTerminateLease:
    def test_terminates_active_lease(self):
        actor = UserFactory()
        lease = LeaseFactory(status=LeaseStatus.ACTIVE, start_date=date.today())
        terminate_lease(
            lease, reason="Tenant moved out", termination_date=date.today(), actor=actor
        )
        lease.refresh_from_db()
        assert lease.status == LeaseStatus.TERMINATED
        assert lease.end_date == date.today()

    def test_cannot_terminate_draft(self):
        actor = UserFactory()
        lease = LeaseFactory(status=LeaseStatus.DRAFT, start_date=date.today())
        with pytest.raises(ValueError):
            terminate_lease(lease, reason="test", termination_date=date.today(), actor=actor)


@pytest.mark.django_db
class TestGetNextInvoicePeriodStart:
    def test_returns_start_date_for_new_lease(self):
        today = date.today()
        lease = LeaseFactory(
            status=LeaseStatus.ACTIVE,
            start_date=today,
        )
        result = get_next_invoice_period_start(lease)
        assert result == today

    def test_returns_none_for_inactive_lease(self):
        lease = LeaseFactory(status=LeaseStatus.DRAFT, start_date=date.today())
        assert get_next_invoice_period_start(lease) is None

    def test_returns_none_for_future_period(self):
        today = date.today()
        lease = LeaseFactory(
            status=LeaseStatus.ACTIVE,
            start_date=today + timedelta(days=5),
        )
        result = get_next_invoice_period_start(lease)
        assert result is None
