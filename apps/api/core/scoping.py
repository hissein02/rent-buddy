"""What a standard account can reach: the properties of the owners linked to it.

Every other role keeps seeing everything.
"""

from django.db.models import Q

from .models import Role


def is_standard(user) -> bool:
    return bool(user and user.is_authenticated and user.role == Role.STANDARD)


def scope_owners(qs, user):
    return qs.filter(account=user) if is_standard(user) else qs


def scope_properties(qs, user):
    return qs.filter(owner__account=user) if is_standard(user) else qs


def scope_units(qs, user):
    return qs.filter(building__owner__account=user) if is_standard(user) else qs


def scope_leases(qs, user):
    return qs.filter(unit__building__owner__account=user) if is_standard(user) else qs


def scope_payments(qs, user):
    return qs.filter(lease__unit__building__owner__account=user) if is_standard(user) else qs


def scope_invoices(qs, user):
    return qs.filter(lease__unit__building__owner__account=user) if is_standard(user) else qs


def scope_tenants(qs, user):
    if not is_standard(user):
        return qs
    from tenants.models import Tenant

    visible = Tenant.objects.filter(
        Q(created_by=user) | Q(leases__unit__building__owner__account=user)
    )
    return qs.filter(pk__in=visible.values("pk"))


class ScopedRelationsMixin:
    """Stop a standard account from linking to records outside its reach.

    `scoped_relations` maps a related field name to a scope function.
    """

    scoped_relations: dict = {}
    hidden_from_standard: tuple = ()

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not is_standard(user):
            return fields
        for name, scope in self.scoped_relations.items():
            fields[name].queryset = scope(fields[name].queryset, user)
        for name in self.hidden_from_standard:
            fields.pop(name, None)
        return fields
