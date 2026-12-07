import uuid, base64, requests
from django.conf import settings

def get_access_token():
    credentials = base64.b64encode(
        f"{settings.MTN_MOMO_API_USER}:{settings.MTN_MOMO_API_KEY}".encode()
    ).decode()
    headers = {
        'Authorization': f'Basic {credentials}',
        'Ocp-Apim-Subscription-Key': settings.MTN_MOMO_SUBSCRIPTION_KEY,
    }
    url = f"{settings.MTN_MOMO_BASE_URL}/collection/token/"
    response = requests.post(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()['access_token']

def request_to_pay(phone_number, amount, reference_id=None, payer_message='', payee_note=''):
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
        'X-Reference-Id': reference_id,
        'X-Target-Environment': settings.MTN_MOMO_ENVIRONMENT,
        'Ocp-Apim-Subscription-Key': settings.MTN_MOMO_SUBSCRIPTION_KEY,
        'Content-Type': 'application/json',
    }
    if settings.MTN_MOMO_CALLBACK_URL:
        headers['X-Callback-Url'] = settings.MTN_MOMO_CALLBACK_URL
    
    payload = {
        'amount': str(int(amount)),
        'currency': settings.MTN_MOMO_CURRENCY,
        'externalId': reference_id,
        'payer': {
            'partyIdType': 'MSISDN',
            'partyId': phone,
        },
        'payerMessage': payer_message or 'Green Nest Payment',
        'payeeNote': payee_note or 'Green Nest Marketplace',
    }
    
    url = f"{settings.MTN_MOMO_BASE_URL}/collection/v1_0/requesttopay"
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    return reference_id

def check_payment_status(reference_id):
    token = get_access_token()
    headers = {
        'Authorization': f'Bearer {token}',
        'X-Target-Environment': settings.MTN_MOMO_ENVIRONMENT,
        'Ocp-Apim-Subscription-Key': settings.MTN_MOMO_SUBSCRIPTION_KEY,
    }
    url = f"{settings.MTN_MOMO_BASE_URL}/collection/v1_0/requesttopay/{reference_id}"
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()
