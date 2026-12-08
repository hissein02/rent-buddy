import django_filters

from .models import Lease, LeaseStatus


class LeaseFilter(django_filters.FilterSet):
    status = django_filters.MultipleChoiceFilter(choices=LeaseStatus.choices)

    class Meta:
        model = Lease
        fields = ["status"]
