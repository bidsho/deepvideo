from django.urls import path
from . import views

app_name = 'subscriptions'

urlpatterns = [
    path('billing/topup/', views.initiate_topup, name='initiate_topup'),
    path('billing/paystack-checkout/', views.process_paystack_payment, name='paystack_checkout'),
    path('billing/verify/', views.verify_paystack_payment, name='verify_paystack'),
    # New Transaction History Route
    path('billing/history/', views.payment_history, name='payment_history'),
]