import requests
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.contrib.auth import get_user_model
from .models import Payment, Plan

User = get_user_model()
PAYSTACK_SECRET = getattr(settings, 'PAYSTACK_SECRET_KEY', 'sk_test_mock_secret_key')

@login_required
def initiate_topup(request):
    plans = Plan.objects.filter(is_active=True).order_by('price_monthly')
    return render(request, 'subscriptions/billing_topup.html', {'plans': plans})


@login_required
def process_paystack_payment(request):
    if request.method == "POST":
        plan_id = request.POST.get('plan_id')
        plan = get_object_or_404(Plan, id=plan_id)
        
        amount_in_kobo = int(plan.price_monthly * 100) 
        
        url = "https://api.paystack.co/transaction/initialize"
        headers = {
            "Authorization": f"Bearer {PAYSTACK_SECRET}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "email": request.user.email,
            "amount": amount_in_kobo,
            "callback_url": request.build_absolute_uri('/subscriptions/billing/verify/'),
            "metadata": {
                "user_id": str(request.user.id),
                "plan_id": str(plan.id),
                "allocated_minutes": plan.allocated_minutes
            }
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            res_data = response.json()
            if res_data.get('status'):
                return redirect(res_data['data']['authorization_url'])
            else:
                messages.error(request, f"Paystack initialization failed: {res_data.get('message')}")
        except Exception:
            messages.error(request, "Connection timeout calling Paystack systems.")
            
    return redirect('subscriptions:initiate_topup')


@login_required
def verify_paystack_payment(request):
    reference = request.GET.get('reference')
    if not reference:
        return redirect('subscriptions:initiate_topup')
        
    url = f"https://api.paystack.co/transaction/verify/{reference}"
    headers = {"Authorization": f"Bearer {PAYSTACK_SECRET}"}
    
    try:
        response = requests.get(url, headers=headers).json()
        if response.get('status') and response['data']['status'] == 'success':
            metadata = response['data']['metadata']
            minutes_to_add = int(metadata['allocated_minutes'])
            amount_paid = response['data']['amount'] / 100
            
            user = request.user
            user.remaining_minutes += minutes_to_add
            user.save()
            
            Payment.objects.get_or_create(
                transaction_id=reference,
                defaults={
                    'user': user,
                    'amount': amount_paid,
                    'payment_gateway': 'paystack',
                    'status': 'succeeded'
                }
            )
            
            # Context delivery configuration mapping for custom payment details page
            return render(request, 'subscriptions/payment_success.html', {
                'amount': amount_paid,
                'minutes': minutes_to_add,
                'reference': reference
            })
        else:
            messages.error(request, "Transaction could not be verified by Paystack.")
    except Exception:
        messages.error(request, "Verification server connectivity failure.")
        
    return redirect('profile_settings')

# Add this function to your existing subscriptions/views.py file

@login_required
def payment_history(request):
    """
    Fetches and displays all recorded historical payments made by the logged-in user.
    """
    payments = Payment.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'subscriptions/payment_history.html', {'payments': payments})