import os
import requests
import hmac
import hashlib
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
log_dir = Path('instance/logs')
log_dir.mkdir(parents=True, exist_ok=True)

payment_logger = logging.getLogger('payment_logger')
payment_logger.setLevel(logging.INFO)

# File handler for payment errors
error_handler = logging.FileHandler(log_dir / 'payment_errors.log')
error_handler.setLevel(logging.ERROR)
error_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
error_handler.setFormatter(error_formatter)
payment_logger.addHandler(error_handler)

# Info handler for all payment activities
info_handler = logging.FileHandler(log_dir / 'payment_activities.log')
info_handler.setLevel(logging.INFO)
info_handler.setFormatter(error_formatter)
payment_logger.addHandler(info_handler)

# Environment detection
IS_RENDER = "RENDER" in os.environ
IS_REPLIT = "REPL_ID" in os.environ or "REPLIT_DB_URL" in os.environ


class PayPalProcessor:
    """PayPal REST API v2 Payment Processor with fallback support"""
    
    def __init__(self, payment_method=None):
        if payment_method:
            self.client_id = payment_method.paypal_client_id
            self.secret = payment_method.paypal_secret
            self.mode = payment_method.paypal_mode or 'sandbox'
        else:
            self.client_id = os.getenv('PAYPAL_CLIENT_ID')
            # Support both PAYPAL_SECRET and PAYPAL_SECRET_KEY for backward compatibility
            self.secret = os.getenv('PAYPAL_SECRET') or os.getenv('PAYPAL_SECRET_KEY')
            self.mode = os.getenv('PAYPAL_MODE', 'sandbox')
        
        self.base_url = 'https://api-m.sandbox.paypal.com' if self.mode == 'sandbox' else 'https://api-m.paypal.com'
        self.fallback_email = os.getenv('PAYPAL_RECEIVE_EMAIL')
        
        payment_logger.info(f"PayPal Processor initialized - Mode: {self.mode}, Environment: {'Render' if IS_RENDER else 'Replit' if IS_REPLIT else 'Local'}")
    
    def get_access_token(self):
        """Get OAuth access token from PayPal"""
        try:
            url = f'{self.base_url}/v1/oauth2/token'
            headers = {
                'Accept': 'application/json',
                'Accept-Language': 'en_US'
            }
            data = {'grant_type': 'client_credentials'}
            
            response = requests.post(
                url, 
                headers=headers, 
                data=data, 
                auth=(self.client_id, self.secret),
                timeout=10
            )
            
            if response.status_code == 200:
                payment_logger.info("PayPal access token obtained successfully")
                return response.json().get('access_token')
            else:
                payment_logger.error(f"Failed to get PayPal access token. Status: {response.status_code}, Response: {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            payment_logger.error(f"PayPal access token request failed: {str(e)}")
            return None
    
    def create_order(self, amount, return_url, cancel_url, description="Donation"):
        """Create PayPal order with error handling and fallback"""
        try:
            access_token = self.get_access_token()
            if not access_token:
                return {
                    'error': 'API connection failed',
                    'fallback': True,
                    'fallback_email': self.fallback_email,
                    'message': 'PayPal API is currently unavailable. Please use manual payment.'
                }
            
            url = f'{self.base_url}/v2/checkout/orders'
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            
            data = {
                'intent': 'CAPTURE',
                'purchase_units': [{
                    'amount': {
                        'currency_code': 'USD',
                        'value': f"{float(amount):.2f}"
                    },
                    'description': description
                }],
                'application_context': {
                    'return_url': return_url,
                    'cancel_url': cancel_url,
                    'brand_name': 'Helping Hands Together',
                    'landing_page': 'BILLING',
                    'user_action': 'PAY_NOW'
                }
            }
            
            response = requests.post(url, json=data, headers=headers, timeout=15)
            
            if response.status_code == 201:
                order = response.json()
                approval_url = next((link['href'] for link in order['links'] if link['rel'] == 'approve'), None)
                
                payment_logger.info(f"PayPal order created successfully. Order ID: {order['id']}, Amount: ${amount}")
                
                return {
                    'success': True,
                    'order_id': order['id'],
                    'approval_url': approval_url
                }
            else:
                payment_logger.error(f"PayPal order creation failed. Status: {response.status_code}, Response: {response.text}")
                return {
                    'error': 'Order creation failed',
                    'fallback': True,
                    'fallback_email': self.fallback_email,
                    'message': 'Unable to create PayPal order. Please try manual payment.'
                }
                
        except requests.exceptions.RequestException as e:
            payment_logger.error(f"PayPal order creation request failed: {str(e)}")
            return {
                'error': str(e),
                'fallback': True,
                'fallback_email': self.fallback_email,
                'message': 'PayPal service is currently unavailable. Please use manual payment option.'
            }
    
    def capture_order(self, order_id):
        """Capture/complete a PayPal order"""
        try:
            access_token = self.get_access_token()
            if not access_token:
                payment_logger.error(f"Failed to capture PayPal order {order_id}: No access token")
                return {'error': 'Failed to get access token'}
            
            url = f'{self.base_url}/v2/checkout/orders/{order_id}/capture'
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
            
            response = requests.post(url, headers=headers, timeout=15)
            
            if response.status_code == 201:
                result = response.json()
                payment_logger.info(f"PayPal order captured successfully. Order ID: {order_id}")
                return result
            else:
                payment_logger.error(f"PayPal order capture failed. Order ID: {order_id}, Status: {response.status_code}, Response: {response.text}")
                return {'error': 'Failed to capture order', 'details': response.text}
                
        except requests.exceptions.RequestException as e:
            payment_logger.error(f"PayPal order capture request failed for order {order_id}: {str(e)}")
            return {'error': str(e)}


class CoinbaseCommerceProcessor:
    """Coinbase Commerce API Processor with fallback support"""
    
    def __init__(self):
        self.api_key = os.getenv('COINBASE_API_KEY')
        self.webhook_secret = os.getenv('COINBASE_WEBHOOK_SECRET')
        self.base_url = 'https://api.commerce.coinbase.com'
        self.fallback_wallet = os.getenv('CRYPTO_WALLET_ADDRESS')
        self.wallet_currency = os.getenv('CRYPTO_CURRENCY', 'BTC')
        
        payment_logger.info(f"Coinbase Commerce Processor initialized - Environment: {'Render' if IS_RENDER else 'Replit' if IS_REPLIT else 'Local'}")
    
    def create_charge(self, name, description, amount, metadata=None):
        """Create Coinbase Commerce charge with error handling and fallback"""
        try:
            if not self.api_key:
                payment_logger.warning("Coinbase API key not configured, using fallback")
                return {
                    'error': 'API not configured',
                    'fallback': True,
                    'fallback_wallet': self.fallback_wallet,
                    'wallet_currency': self.wallet_currency,
                    'message': 'Crypto API unavailable. Please send payment to the wallet address provided.'
                }
            
            url = f'{self.base_url}/charges'
            headers = {
                'Content-Type': 'application/json',
                'X-CC-Api-Key': self.api_key,
                'X-CC-Version': '2018-03-22'
            }
            
            data = {
                'name': name,
                'description': description,
                'pricing_type': 'fixed_price',
                'local_price': {
                    'amount': f"{float(amount):.2f}",
                    'currency': 'USD'
                },
                'metadata': metadata or {},
                'redirect_url': metadata.get('redirect_url') if metadata else None,
                'cancel_url': metadata.get('cancel_url') if metadata else None
            }
            
            response = requests.post(url, json=data, headers=headers, timeout=15)
            
            if response.status_code == 201:
                result = response.json()
                payment_logger.info(f"Coinbase charge created successfully. Charge ID: {result['data']['id']}, Amount: ${amount}")
                
                return {
                    'success': True,
                    'charge_id': result['data']['id'],
                    'hosted_url': result['data']['hosted_url'],
                    'code': result['data']['code']
                }
            else:
                payment_logger.error(f"Coinbase charge creation failed. Status: {response.status_code}, Response: {response.text}")
                return {
                    'error': 'Charge creation failed',
                    'fallback': True,
                    'fallback_wallet': self.fallback_wallet,
                    'wallet_currency': self.wallet_currency,
                    'message': 'Unable to create crypto charge. Please use manual wallet payment.'
                }
                
        except requests.exceptions.RequestException as e:
            payment_logger.error(f"Coinbase charge creation request failed: {str(e)}")
            return {
                'error': str(e),
                'fallback': True,
                'fallback_wallet': self.fallback_wallet,
                'wallet_currency': self.wallet_currency,
                'message': 'Coinbase Commerce API is unreachable. Please send crypto manually to the provided wallet.'
            }
    
    def verify_webhook(self, signature, body):
        """Verify Coinbase Commerce webhook signature"""
        try:
            computed_signature = hmac.new(
                self.webhook_secret.encode('utf-8'),
                body,
                hashlib.sha256
            ).hexdigest()
            
            is_valid = signature == computed_signature
            payment_logger.info(f"Coinbase webhook verification: {'Success' if is_valid else 'Failed'}")
            return is_valid
            
        except Exception as e:
            payment_logger.error(f"Coinbase webhook verification error: {str(e)}")
            return False


class PaystackPayment:
    """Paystack Payment Processor with Card Payment Support"""
    
    def __init__(self, payment_method=None):
        if payment_method:
            self.secret_key = payment_method.paystack_secret_key
            self.public_key = payment_method.paystack_public_key
        else:
            self.secret_key = os.getenv('PAYSTACK_SECRET_KEY')
            self.public_key = os.getenv('PAYSTACK_PUBLIC_KEY')
        self.base_url = 'https://api.paystack.co'
        
        payment_logger.info(f"Paystack Processor initialized - Environment: {'Render' if IS_RENDER else 'Replit' if IS_REPLIT else 'Local'}")
    
    def initialize_transaction(self, email, amount, reference, callback_url):
        try:
            url = f'{self.base_url}/transaction/initialize'
            headers = {
                'Authorization': f'Bearer {self.secret_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'email': email,
                'amount': int(amount * 100),  # Paystack uses kobo/cents
                'reference': reference,
                'callback_url': callback_url
            }
            
            response = requests.post(url, json=data, headers=headers, timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                if result['status']:
                    payment_logger.info(f"Paystack transaction initialized. Reference: {reference}")
                    return {
                        'authorization_url': result['data']['authorization_url'],
                        'access_code': result['data']['access_code'],
                        'reference': result['data']['reference']
                    }
            
            payment_logger.error(f"Paystack initialization failed. Status: {response.status_code}")
            return {'error': 'Failed to initialize transaction'}
            
        except requests.exceptions.RequestException as e:
            payment_logger.error(f"Paystack initialization request failed: {str(e)}")
            return {'error': str(e)}
    
    def verify_transaction(self, reference):
        try:
            url = f'{self.base_url}/transaction/verify/{reference}'
            headers = {
                'Authorization': f'Bearer {self.secret_key}'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result['status'] and result['data']['status'] == 'success':
                    payment_logger.info(f"Paystack transaction verified successfully. Reference: {reference}")
                    return {'status': 'success', 'data': result['data']}
            
            payment_logger.warning(f"Paystack transaction verification failed. Reference: {reference}")
            return {'status': 'failed'}
            
        except requests.exceptions.RequestException as e:
            payment_logger.error(f"Paystack verification request failed: {str(e)}")
            return {'status': 'failed', 'error': str(e)}
    
    def verify_webhook(self, signature, body):
        try:
            computed_signature = hmac.new(
                self.secret_key.encode('utf-8'),
                body,
                hashlib.sha512
            ).hexdigest()
            
            return signature == computed_signature
        except Exception as e:
            payment_logger.error(f"Paystack webhook verification error: {str(e)}")
            return False


def get_payment_processor(payment_type, payment_method=None):
    """Factory function to get appropriate payment processor"""
    processors = {
        'paypal': lambda: PayPalProcessor(payment_method),
        'paystack': lambda: PaystackPayment(payment_method),
        'crypto': lambda: CoinbaseCommerceProcessor()
    }
    
    processor_class = processors.get(payment_type)
    if processor_class:
        return processor_class()
    
    payment_logger.warning(f"Unknown payment processor requested: {payment_type}")
    return None


def get_manual_payment_info(payment_type):
    """Get manual payment instructions for fallback scenarios"""
    if payment_type == 'paypal':
        return {
            'type': 'PayPal',
            'email': os.getenv('PAYPAL_RECEIVE_EMAIL'),
            'instructions': f"Please send your payment to: {os.getenv('PAYPAL_RECEIVE_EMAIL')}"
        }
    elif payment_type == 'crypto':
        return {
            'type': 'Cryptocurrency',
            'wallet': os.getenv('CRYPTO_WALLET_ADDRESS'),
            'currency': os.getenv('CRYPTO_CURRENCY', 'BTC'),
            'instructions': f"Please send {os.getenv('CRYPTO_CURRENCY', 'BTC')} to wallet: {os.getenv('CRYPTO_WALLET_ADDRESS')}"
        }
    return None
