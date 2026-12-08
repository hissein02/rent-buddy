"""
python manage.py seed_data

Demo owners, properties, units, tenants, leases, rent and payments, in US dollars.
Creates no accounts that can sign in.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from audit.models import AuditLog
from billing.models import Allocation, Invoice, Payment, PaymentMethod
from billing.services.invoice_service import generate_invoice
from billing.services.rent_service import mark_paid
from core.money import whole
from core.services import system_user
from portfolio.models import Owner, Property, Unit
from reports.services import _iter_billing_periods
from tenants.models import Currency, Lease, LeaseStatus, Tenant

OWNERS = {
    "parker": {"first_name": "May", "last_name": "Parker", "email": "may.parker@example.com"},
    "lexcorp": {"company_name": "LexCorp", "email": "rentals@lexcorp.example.com"},
    "wong": {"first_name": "Wong", "last_name": "", "email": "wong@example.com"},
    "collins": {"first_name": "Walter", "last_name": "Collins", "email": "walter@example.com"},
    "wayne": {"first_name": "Bruce", "last_name": "Wayne", "email": "bruce.wayne@example.com"},
    "fisk": {"first_name": "Wilson", "last_name": "Fisk", "email": "wilson.fisk@example.com"},
    "stark": {"first_name": "Tony", "last_name": "Stark", "email": "tony.stark@example.com"},
}

# key: name, type, owner, street, city
PROPERTIES = {
    "ingram": ("Parker House", "residential", "parker", "20 Ingram Street, Forest Hills", "Queens"),
    "clinton": ("344 Clinton Street", "residential", "lexcorp", "344 Clinton Street", "Metropolis"),
    "sanctum": ("Sanctum Sanctorum", "mixed", "wong", "177A Bleecker Street", "New York"),
    "baxter": ("Baxter Building", "mixed", "collins", "42nd Street and Madison Avenue", "New York"),
    "eastend": ("East End Apartments", "residential", "wayne", "East End", "Gotham City"),
    "kitchen": ("Hell's Kitchen Offices", "commercial", "fisk", "Hell's Kitchen", "New York"),
    "mansion": ("Avengers Mansion", "residential", "stark", "890 Fifth Avenue", "New York"),
}

UNITS = [
    ("ingram", "Upstairs Room", "studio"),
    ("ingram", "Basement", "studio"),
    ("clinton", "Apt 3B", "apartment"),
    ("clinton", "Apt 5A", "apartment"),
    ("sanctum", "Main Residence", "apartment"),
    ("baxter", "Top Floors", "apartment"),
    ("baxter", "Office 12", "office"),
    ("eastend", "Apt 9", "apartment"),
    ("eastend", "Apt 10", "apartment"),
    ("kitchen", "Suite 2", "office"),
    ("kitchen", "Ground Floor Shop", "shop"),
    ("mansion", "Main House", "villa"),
]

# name, email, phone, unit, monthly rent, paid every n months, month of the year the
# first period starts, and how the latest periods were paid
TENANTS = [
    (
        ("Peter", "Parker"),
        "peter.parker@example.com",
        "+1 555 0101",
        "Upstairs Room",
        900,
        1,
        1,
        "late",
    ),
    (("Clark", "Kent"), "clark.kent@example.com", "+1 555 0102", "Apt 3B", 1450, 1, 1, "paid"),
    (
        ("Stephen", "Strange"),
        "stephen.strange@example.com",
        "+1 555 0103",
        "Main Residence",
        3200,
        3,
        2,
        "paid",
    ),
    (
        ("Reed", "Richards"),
        "reed.richards@example.com",
        "+1 555 0104",
        "Top Floors",
        5500,
        6,
        3,
        "paid",
    ),
    (("Selina", "Kyle"), "selina.kyle@example.com", "+1 555 0105", "Apt 9", 1100, 1, 1, "partial"),
    (
        "Nelson & Murdock",
        "office@nelsonmurdock.example.com",
        "+1 555 0106",
        "Suite 2",
        1800,
        3,
        1,
        "current",
    ),
    (
        "The Avengers",
        "mansion@avengers.example.com",
        "+1 555 0107",
        "Main House",
        4000,
        12,
        7,
        "paid",
    ),
]

METHODS = [PaymentMethod.BANK_TRANSFER, PaymentMethod.CHECK, PaymentMethod.MOBILE_MONEY]


class Command(BaseCommand):
    help = "Seed the database with demo data"

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Flush all data before seeding")

    def handle(self, *args, **options):
        if options["flush"]:
            self.stdout.write("Flushing data...")
            # Order matters: each of these is referenced by the ones before it.
            for model in (
                Allocation,
                Payment,
                Invoice,
                AuditLog,
                Lease,
                Tenant,
                Unit,
                Property,
                Owner,
            ):
                model.objects.all().delete()

        with transaction.atomic():
            self._seed()

        self.stdout.write(self.style.SUCCESS("Seed data created successfully."))

    def _seed(self):
        # Records need an author. No account anyone can sign in with is created.
        actor = system_user()

        owners = {}
        for key, details in OWNERS.items():
            company = "company_name" in details
            lookup = (
                {"company_name": details["company_name"]}
                if company
                else {"first_name": details["first_name"], "last_name": details["last_name"]}
            )
            owners[key], _ = Owner.objects.get_or_create(
                **lookup, defaults={**details, "is_company": company}
            )

        properties = {}
        for key, (name, kind, owner, street, city) in PROPERTIES.items():
            properties[key], _ = Property.objects.get_or_create(
                name=name,
                defaults={
                    "property_type": kind,
                    "owner": owners[owner],
                    "address_line1": street,
                    "city": city,
                    "country": "United States",
                },
            )

        units = {}
        for building, name, kind in UNITS:
            units[name], _ = Unit.objects.get_or_create(
                building=properties[building], name=name, defaults={"unit_type": kind}
            )

        today = date.today()
        # From last year, so that year and this one both run January to December.
        first_year = today.year - 1

        for index, (name, email, phone, unit, rent, every, month, habit) in enumerate(TENANTS):
            company = isinstance(name, str)
            names = (
                {"company_name": name} if company else {"first_name": name[0], "last_name": name[1]}
            )
            tenant, _ = Tenant.objects.get_or_create(
                email=email, defaults={"phone": phone, "is_company": company, **names}
            )
            if Lease.objects.filter(unit=units[unit], status=LeaseStatus.ACTIVE).exists():
                continue
            lease = Lease.objects.create(
                unit=units[unit],
                tenant=tenant,
                status=LeaseStatus.ACTIVE,
                start_date=date(first_year, month, 1),
                rent_unit_price=Decimal(rent),
                currency=Currency.USD,
                billing_interval_months=every,
                created_by=actor,
            )
            self._history(lease, habit, METHODS[index % len(METHODS)], actor, today)
            self.stdout.write(f"Created lease for {tenant.display_name} in {units[unit]}")

    def _history(self, lease, habit, method, actor, today):
        """Record rent up to today and pay it the way this tenant tends to."""
        periods = [start for start, _end in _iter_billing_periods(lease, lease.start_date, today)]
        for number, period in enumerate(periods):
            invoice = generate_invoice(lease, period, actor)
            from_the_end = len(periods) - 1 - number
            amount = None  # the whole rent
            if from_the_end == 0 and habit != "paid":
                continue  # the latest period is still due
            if from_the_end == 1 and habit == "late":
                continue
            if from_the_end == 1 and habit == "partial":
                amount = whole(invoice.total_amount / 2)
            paid_on = min(period + timedelta(days=2), today)
            mark_paid(invoice, actor, paid_on, method, amount)
