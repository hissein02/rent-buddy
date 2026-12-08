from django.contrib import admin

from .models import Allocation, Invoice, Payment


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["__str__", "due_date", "total_amount", "paid_amount", "status"]
    list_filter = ["status", "currency"]
    raw_id_fields = ["lease"]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["__str__", "payment_method", "status"]
    list_filter = ["status", "payment_method"]
    raw_id_fields = ["lease"]


@admin.register(Allocation)
class AllocationAdmin(admin.ModelAdmin):
    list_display = ["__str__", "created_at"]
    raw_id_fields = ["payment", "invoice"]
