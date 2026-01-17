"""
Payment utilities for Razorpay integration
"""
import razorpay
from django.conf import settings


def get_razorpay_client():
    """Initialize and return Razorpay client"""
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        raise ValueError("Razorpay credentials are not configured in settings")
    
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def create_payment_order(amount, bill_id, customer_info):
    """
    Create a Razorpay payment link using Payment Links API
    
    Args:
        amount: Payment amount in rupees
        bill_id: Electricity bill ID
        customer_info: Dict with customer details (name, mobile, email)
    
    Returns:
        dict: Payment link details including link URL, order_id, amount, etc.
    """
    client = get_razorpay_client()
    
    # Convert amount to paise (Razorpay requires amount in smallest currency unit)
    amount_paise = int(amount * 100)
    
    # Get callback URL from settings
    base_url = getattr(settings, 'APP_BASE_URL', 'http://localhost:8000')
    callback_url = f"{base_url}/payment/callback/"
    
    # Prepare customer mobile in E.164 format (required by Razorpay)
    customer_mobile = customer_info.get('mobile', '')
    if customer_mobile:
        # Remove any non-digit characters
        import re
        customer_mobile = re.sub(r'\D', '', str(customer_mobile))
        # Add +91 if not present and number is 10 digits
        if len(customer_mobile) == 10:
            customer_mobile = f"+91{customer_mobile}"
        elif not customer_mobile.startswith('+'):
            customer_mobile = f"+{customer_mobile}"
    
    # Create unique reference_id with timestamp to avoid conflicts with existing payment links
    import time
    timestamp = int(time.time())
    reference_id = f'bill_{bill_id}_{timestamp}'
    
    payment_link_data = {
        'amount': amount_paise,
        'currency': 'INR',
        'accept_partial': False,
        'description': f'Electricity Bill Payment - Bill #{bill_id}',
        'customer': {
            'name': customer_info.get('name', 'Customer'),
            'contact': customer_mobile,
            'email': customer_info.get('email', ''),
        },
        'notify': {
            'sms': False,  # We'll handle notifications via WhatsApp
            'email': False
        },
        'reminder_enable': True,
        'callback_url': callback_url,
        'callback_method': 'get',
        'reference_id': reference_id,
        'notes': {
            'bill_id': str(bill_id),
            'customer_name': customer_info.get('name', ''),
        }
    }
    
    try:
        payment_link = client.payment_link.create(data=payment_link_data)
        return {
            'success': True,
            'payment_link_id': payment_link['id'],
            'payment_link_url': payment_link['short_url'],  # This is the shareable link
            'order_id': payment_link.get('order_id', ''),
            'amount': amount,
            'amount_paise': amount_paise,
            'currency': payment_link['currency'],
            'reference_id': payment_link.get('reference_id'),
            'status': payment_link['status'],
            'created_at': payment_link.get('created_at')
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def verify_payment_signature(order_id, payment_id, signature):
    """
    Verify Razorpay payment signature
    
    Args:
        order_id: Razorpay order ID
        payment_id: Razorpay payment ID
        signature: Razorpay signature
    
    Returns:
        dict: Verification result with success status
    """
    client = get_razorpay_client()
    
    try:
        params_dict = {
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }
        client.utility.verify_payment_signature(params_dict)
        return {
            'success': True,
            'message': 'Payment signature verified successfully'
        }
    except razorpay.errors.SignatureVerificationError as e:
        return {
            'success': False,
            'error': 'Invalid payment signature',
            'details': str(e)
        }
    except Exception as e:
        return {
            'success': False,
            'error': 'Signature verification failed',
            'details': str(e)
        }


def get_payment_details(payment_id):
    """
    Fetch payment details from Razorpay
    
    Args:
        payment_id: Razorpay payment ID
    
    Returns:
        dict: Payment details
    """
    client = get_razorpay_client()
    
    try:
        payment = client.payment.fetch(payment_id)
        return {
            'success': True,
            'payment_id': payment['id'],
            'order_id': payment.get('order_id'),
            'amount': payment['amount'] / 100,  # Convert from paise to rupees
            'currency': payment['currency'],
            'status': payment['status'],
            'method': payment.get('method'),
            'created_at': payment.get('created_at'),
            'email': payment.get('email'),
            'contact': payment.get('contact'),
            'bank': payment.get('bank'),
            'card_id': payment.get('card_id')
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def get_order_details(order_id):
    """
    Fetch order details from Razorpay
    
    Args:
        order_id: Razorpay order ID
    
    Returns:
        dict: Order details
    """
    client = get_razorpay_client()
    
    try:
        order = client.order.fetch(order_id)
        return {
            'success': True,
            'order_id': order['id'],
            'amount': order['amount'] / 100,  # Convert from paise to rupees
            'amount_paid': order.get('amount_paid', 0) / 100,
            'amount_due': order.get('amount_due', 0) / 100,
            'currency': order['currency'],
            'receipt': order.get('receipt'),
            'status': order['status'],
            'attempts': order.get('attempts', 0),
            'created_at': order.get('created_at'),
            'notes': order.get('notes', {})
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def generate_payment_link(payment_link_id, bill_id):
    """
    Get payment link URL from Razorpay payment link ID
    
    Args:
        payment_link_id: Razorpay payment link ID
        bill_id: Bill ID for reference
    
    Returns:
        str: Payment link URL (short_url from Razorpay)
    """
    try:
        client = get_razorpay_client()
        payment_link = client.payment_link.fetch(payment_link_id)
        return payment_link.get('short_url', '')
    except Exception as e:
        # Fallback: return manual link if fetch fails
        base_url = getattr(settings, 'APP_BASE_URL', 'http://localhost:8000')
        return f"{base_url}/pay/{payment_link_id}/"


def create_payment_for_bills(bills_data):
    """
    Create payment orders for multiple bills
    
    Args:
        bills_data: List of bill data dictionaries
    
    Returns:
        dict: Results with payment links for each bill
    """
    results = {
        'success': [],
        'failed': [],
        'payment_links': {}
    }
    
    for bill in bills_data:
        bill_id = bill.get('id')
        
        try:
            # Check if bill has outstanding amount
            outstanding = float(bill.get('outstanding', 0))
            if outstanding <= 0:
                results['failed'].append({
                    'bill_id': bill_id,
                    'error': 'No outstanding amount',
                    'amount': outstanding
                })
                continue
            
            # Create payment order
            customer_info = {
                'name': bill.get('name', ''),
                'mobile': bill.get('mobile_number', ''),
                'email': bill.get('email', '')
            }
            
            order_result = create_payment_order(outstanding, bill_id, customer_info)
            
            if order_result['success']:
                payment_result = generate_payment_link(bill, order_result['order_id'])
                
                if payment_result['success']:
                    results['success'].append({
                        'bill_id': bill_id,
                        'order_id': order_result['order_id'],
                        'amount': outstanding,
                        'customer_name': bill.get('name', '')
                    })
                    results['payment_links'][str(bill_id)] = payment_result['payment_url']
                else:
                    results['failed'].append({
                        'bill_id': bill_id,
                        'error': payment_result.get('error', 'Failed to generate payment link'),
                        'amount': outstanding
                    })
            else:
                results['failed'].append({
                    'bill_id': bill_id,
                    'error': order_result.get('error', 'Failed to create payment order'),
                    'amount': outstanding
                })
                
        except Exception as e:
            results['failed'].append({
                'bill_id': bill_id,
                'error': str(e),
                'amount': bill.get('outstanding', 0)
            })
    
    results['total'] = len(bills_data)
    results['success_count'] = len(results['success'])
    results['failed_count'] = len(results['failed'])
    
    return results


def format_amount_for_display(amount):
    """
    Format amount for display (with Rupee symbol)
    
    Args:
        amount: Amount in rupees
    
    Returns:
        str: Formatted amount string
    """
    try:
        amount_float = float(amount)
        return f"₹{amount_float:,.2f}"
    except (ValueError, TypeError):
        return f"₹0.00"


def get_payment_status_description(status):
    """
    Get human-readable description of payment status
    
    Args:
        status: Razorpay payment status
    
    Returns:
        str: Human-readable status description
    """
    status_map = {
        'created': 'Payment initiated',
        'authorized': 'Payment authorized',
        'captured': 'Payment completed',
        'refunded': 'Payment refunded',
        'failed': 'Payment failed',
        'pending': 'Payment pending'
    }
    
    return status_map.get(status, status.capitalize())


def check_payment_status_from_razorpay(payment_link_id):
    """
    Manually check payment status from Razorpay API
    
    Args:
        payment_link_id: Razorpay payment link ID
    
    Returns:
        dict: Payment status information
    """
    client = get_razorpay_client()
    try:
        payment_link = client.payment_link.fetch(payment_link_id)
        return {
            'success': True,
            'status': payment_link.get('status'),
            'amount_paid': payment_link.get('amount_paid', 0) / 100,
            'payments': payment_link.get('payments', [])
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }