from django.core.management.base import BaseCommand

from billing.services.invoice_service import generate_due_invoices_for_all_active_leases
from core.services import system_user
from tenants.models import Lease
from tenants.services import close_ended_leases


class Command(BaseCommand):
    help = "Record the rent that has fallen due and close leases whose end date has passed."

    def handle(self, *args, **options):
        actor = system_user()
        recorded = generate_due_invoices_for_all_active_leases(actor)
        close_ended_leases(actor, Lease.objects.all())
        self.stdout.write(f"Recorded {len(recorded)} rent period(s).")
