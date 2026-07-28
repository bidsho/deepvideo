from django.contrib import admin
from .models import Plan, Subscription, Payment

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_monthly', 'allocated_minutes', 'hours_equivalent', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)
    ordering = ('price_monthly',)
    
    def hours_equivalent(self, obj):
        hours = obj.allocated_minutes / 60
        return f"{hours:.1f} Hours"
    hours_equivalent.short_description = "Duration (Hours)"

    fieldsets = (
        ("Core Labels", {
            'fields': ('name', 'is_active')
        }),
        ("Credit Metrics Configuration", {
            'fields': ('allocated_minutes', 'max_participants'),
        }),
        ("Financial Layouts", {
            'fields': ('price_monthly', 'price_yearly'),
        }),
    )

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'billing_cycle', 'status', 'start_date', 'end_date')
    list_filter = ('status', 'plan')
    search_fields = ('user__username', 'user__email')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'user', 'amount', 'payment_gateway', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    readonly_fields = ('created_at',)