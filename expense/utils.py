import requests
from decimal import Decimal
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)

EXCHANGE_RATE_API_KEY = '4f414c76b7eaa50cb2990b60'
BASE_URL = 'https://v6.exchangerate-api.com/v6'

def get_supported_currencies():
    """
    Get list of all supported currencies from the API using /codes endpoint
    Returns a list of tuples (currency_code, display_name) suitable for Django choice fields
    """
    url = f"{BASE_URL}/{EXCHANGE_RATE_API_KEY}/codes"
    print(f"Fetching currencies from: {url}")
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get('result') == 'success' and 'supported_codes' in data:
            # Format for Django choice field: (code, display_name)
            currencies = [
                (code, f"{code} - {name}")
                for code, name in data['supported_codes']
            ]
            print(f"Successfully loaded {len(currencies)} currencies")
            return currencies
    except Exception as e:
        print(f"Error fetching currencies: {str(e)}")
    
    # Fallback currencies in case of API failure
    print("Using fallback currency list")
    return [
        ('USD', 'USD - US Dollar'),
        ('EUR', 'EUR - Euro'),
        ('GBP', 'GBP - British Pound'),
        ('JPY', 'JPY - Japanese Yen'),
        ('CNY', 'CNY - Chinese Yuan'),
        ('INR', 'INR - Indian Rupee'),
    ]

def get_exchange_rate(base_currency, target_currency, amount=None):
    """
    Get exchange rate between two currencies and optionally convert an amount
    Returns a dictionary with conversion details or None on failure
    
    Args:
        base_currency (str): Source currency code (e.g., 'USD')
        target_currency (str): Target currency code (e.g., 'EUR')
        amount (float, optional): Amount to convert. Defaults to None.
        
    Returns:
        dict: Conversion details including rates and converted amount if requested
    """
    # Validate inputs
    if not base_currency or not target_currency:
        print("Missing currency codes")
        return None

    # Normalize currency codes (ensure uppercase)
    base_currency = base_currency.upper().strip()
    target_currency = target_currency.upper().strip()
    
    # If currencies are the same, no conversion needed
    if base_currency == target_currency:
        rate = Decimal('1.0')
        result = {
            'base_code': base_currency,
            'target_code': target_currency,
            'conversion_rate': rate
        }
        if amount:
            result['conversion_result'] = Decimal(str(amount))
        print(f"Same currency conversion: {amount} {base_currency} = {amount} {target_currency}")
        return result

    # Construct API URL based on whether amount is provided
    if amount:
        url = f"{BASE_URL}/{EXCHANGE_RATE_API_KEY}/pair/{base_currency}/{target_currency}/{amount}"
    else:
        url = f"{BASE_URL}/{EXCHANGE_RATE_API_KEY}/pair/{base_currency}/{target_currency}"
    
    print(f"API Request: Converting from {base_currency} to {target_currency}")
    print(f"Fetching exchange rate from: {url}")
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get('result') == 'success':
            # Verify the returned currencies match what we requested
            if data['base_code'] != base_currency or data['target_code'] != target_currency:
                print(f"Warning: API returned different currencies: {data['base_code']} to {data['target_code']}")
                
            # Create result object
            result = {
                'base_code': data['base_code'],
                'target_code': data['target_code'],
                'conversion_rate': Decimal(str(data['conversion_rate'])),
                'time_last_update_utc': data.get('time_last_update_utc', 'Unknown'),
                'time_next_update_utc': data.get('time_next_update_utc', 'Unknown')
            }
            
            # Add conversion result if amount was provided
            if amount and 'conversion_result' in data:
                result['conversion_result'] = Decimal(str(data['conversion_result'])).quantize(Decimal('0.01'))
                print(f"Converted: {amount} {base_currency} = {result['conversion_result']} {target_currency}")
            elif amount:
                # Calculate manually if API doesn't provide conversion_result
                result['conversion_result'] = (Decimal(str(amount)) * result['conversion_rate']).quantize(Decimal('0.01'))
                print(f"Manually calculated: {amount} {base_currency} = {result['conversion_result']} {target_currency}")
                
            return result
    except Exception as e:
        print(f"Error fetching exchange rate: {str(e)}")
    
    print(f"Could not get exchange rate for {base_currency} to {target_currency}")
    return None
