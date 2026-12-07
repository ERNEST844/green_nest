import uuid, requests
from django.conf import settings

def get_access_token():
    url = f"{settings.AIRTEL_BASE_URL}/auth/oauth2/token"
    payload = {
        'client_id': settings.AIRTEL_CLIENT_ID,
        'client_secret': settings.AIRTEL_CLIENT_SECRET,
        'grant_type': 'client_credentials',
    }
    headers = {'Content-Type': 'application/json', 'Accept': '*/*'}
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()['access_token']

def request_payment(phone_number, amount, reference_id=None, description='Green Nest Payment'):
    if reference_id is None:
        reference_id = str(uuid.uuid4())
    
    token = get_access_token()
    phone = phone_number.strip().lstrip('+')
    if phone.startswith('0'):
        phone = '256' + phone[1:]
    elif not phone.startswith('256'):
        phone = '256' + phone
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'Accept': '*/*',
        'X-Country': settings.AIRTEL_COUNTRY,
        'X-Currency': settings.AIRTEL_CURRENCY,
    }
    
    payload = {
        'reference': reference_id,
        'subscriber': {
            'country': settings.AIRTEL_COUNTRY,
            'currency': settings.AIRTEL_CURRENCY,
            'msisdn': phone,
        },
        'transaction': {
            'amount': int(amount),
            'country': settings.AIRTEL_COUNTRY,
            'currency': settings.AIRTEL_CURRENCY,
            'id': reference_id,
        },
    }
    
    url = f"{settings.AIRTEL_BASE_URL}/merchant/v2/payments/"
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()

def check_payment_status(transaction_id):
    token = get_access_token()
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': '*/*',
        'X-Country': settings.AIRTEL_COUNTRY,
        'X-Currency': settings.AIRTEL_CURRENCY,
    }
    url = f"{settings.AIRTEL_BASE_URL}/standard/v1/payments/{transaction_id}"
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()
