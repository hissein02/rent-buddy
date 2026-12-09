from datetime import date

import django_filters

from .models import Lease, LeaseStatus


class LeaseFilter(django_filters.FilterSet):
    status = django_filters.MultipleChoiceFilter(choices=LeaseStatus.choices)
    # True: leases that start after today. False: those that have already started.
    upcoming = django_filters.BooleanFilter(method="filter_upcoming")

    class Meta:
        model = Lease
        fields = ["status"]

    def filter_upcoming(self, queryset, name, value):
        today = date.today()
        return (
            queryset.filter(start_date__gt=today)
            if value
            else queryset.filter(start_date__lte=today)
        )
