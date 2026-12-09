import django_filters

from .models import Attachment


class AttachmentFilter(django_filters.FilterSet):
    # Files of every payment made towards one rent period.
    invoice = django_filters.NumberFilter(method="filter_invoice")

    class Meta:
        model = Attachment
        fields = ["lease", "payment", "tenant", "property", "unit"]

    def filter_invoice(self, queryset, name, value):
        return queryset.filter(payment__allocations__invoice_id=value).distinct()
