"""
Messaging utilities for Twilio WhatsApp and SMS integration
"""
from twilio.rest import Client
from django.conf import settings
import json
import re


def get_twilio_client():
    """Initialize and return Twilio client"""
    return Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


def normalize_phone_number(phone_number, country_code=None):
    """
    Normalize phone number to E.164 format
    
    Args:
        phone_number: Phone number in various formats
        country_code: Default country code if not present (e.g., '91' for India)
    
    Returns:
        str: Normalized phone number in E.164 format
    """
    if not phone_number:
        return ""
    
    # Remove all non-digit characters except '+'
    cleaned = re.sub(r'[^\d+]', '', str(phone_number))
    
    # If it already starts with +, return as is
    if cleaned.startswith('+'):
        return cleaned
    
    # If it starts with 00 (international dialing code), replace with +
    if cleaned.startswith('00'):
        cleaned = '+' + cleaned[2:]
        return cleaned
    
    # If no country code is provided, use settings default or return as is
    if country_code is None:
        country_code = getattr(settings, 'DEFAULT_COUNTRY_CODE', '91')
    
    # Add country code if needed
    if not cleaned.startswith(country_code):
        # Remove leading 0 if present
        if cleaned.startswith('0'):
            cleaned = cleaned[1:]
        cleaned = f'+{country_code}{cleaned}'
    else:
        cleaned = f'+{cleaned}'
    
    return cleaned


def send_whatsapp_template(to_number, content_sid, content_variables):
    """
    Send WhatsApp message using Twilio Content Template
    
    Args:
        to_number: Recipient phone number (with country code, e.g., +918228904121)
        content_sid: Twilio Content Template SID (e.g., HXb5b62575e6e4ff6129ad7c8efe1f983e)
        content_variables: Dict of template variables (e.g., {"1":"12/1","2":"3pm"})
    
    Returns:
        dict: Message status and SID
    """
    try:
        client = get_twilio_client()
        
        # Validate settings
        if not settings.TWILIO_ACCOUNT_SID or settings.TWILIO_ACCOUNT_SID == 'your_twilio_account_sid_here':
            return {
                'success': False,
                'sid': '',
                'status': 'failed',
                'error_message': 'Twilio Account SID not configured.'
            }
        
        if not settings.TWILIO_AUTH_TOKEN or settings.TWILIO_AUTH_TOKEN == 'your_twilio_auth_token_here':
            return {
                'success': False,
                'sid': '',
                'status': 'failed',
                'error_message': 'Twilio Auth Token not configured.'
            }
        
        # Normalize recipient number
        to_number = normalize_phone_number(to_number)
        
        # Format recipient number for WhatsApp
        if not to_number.startswith('whatsapp:'):
            to_whatsapp = f'whatsapp:{to_number}'
        else:
            to_whatsapp = to_number
        
        # Ensure FROM number is correctly formatted
        from_whatsapp = settings.TWILIO_WHATSAPP_NUMBER
        if not from_whatsapp.startswith('whatsapp:'):
            from_whatsapp = f'whatsapp:{from_whatsapp}'
        
        # Prepare content variables
        if isinstance(content_variables, dict):
            content_variables_json = json.dumps(content_variables)
        else:
            content_variables_json = str(content_variables)
        
        # Create message with template
        message = client.messages.create(
            from_=from_whatsapp,
            content_sid=content_sid,
            content_variables=content_variables_json,
            to=to_whatsapp
        )
        
        return {
            'success': True,
            'sid': message.sid,
            'status': message.status,
            'error_message': ''
        }
    except Exception as e:
        error_msg = str(e)
        if 'authenticate' in error_msg.lower():
            error_msg = 'Authentication failed. Check Twilio credentials in .env file.'
        elif 'content' in error_msg.lower():
            error_msg = f'Template error: {error_msg}. Make sure content_sid is approved in Twilio.'
        
        return {
            'success': False,
            'sid': '',
            'status': 'failed',
            'error_message': error_msg
        }


def send_whatsapp_message(to_number, message_body, use_template=False, content_sid=None, content_variables=None):
    """
    Send WhatsApp message via Twilio (plain text or template)
    
    Args:
        to_number: Recipient phone number
        message_body: Plain text message body (if not using template)
        use_template: Whether to use content template
        content_sid: Template SID if using template
        content_variables: Template variables if using template
    
    Returns:
        dict: Message status and SID
    """
    if use_template and content_sid:
        return send_whatsapp_template(to_number, content_sid, content_variables or {})

    try:
        client = get_twilio_client()

        # Validate credentials
        if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN:
            return {
                'success': False,
                'sid': '',
                'status': 'failed',
                'error_message': 'Twilio credentials not configured in .env'
            }

        # Normalize recipient number
        to_number = normalize_phone_number(to_number)
        
        # Format recipient number for WhatsApp
        if not to_number.startswith('whatsapp:'):
            to_whatsapp = f'whatsapp:{to_number}'
        else:
            to_whatsapp = to_number

        # Ensure FROM number is correctly formatted
        from_whatsapp = settings.TWILIO_WHATSAPP_NUMBER
        if not from_whatsapp.startswith('whatsapp:'):
            from_whatsapp = f'whatsapp:{from_whatsapp}'

        # Create message
        message = client.messages.create(
            body=message_body,
            from_=from_whatsapp,
            to=to_whatsapp
        )

        return {
            'success': True,
            'sid': message.sid,
            'status': message.status,
            'error_message': ''
        }

    except Exception as e:
        return {
            'success': False,
            'sid': '',
            'status': 'failed',
            'error_message': str(e)
        }


def send_sms_message(to_number, message_body):
    """
    Send SMS via Twilio
    
    Args:
        to_number: Recipient phone number (with country code)
        message_body: Message text
    
    Returns:
        dict: Message status and SID
    """
    client = get_twilio_client()
    
    try:
        # Normalize recipient number
        to_number = normalize_phone_number(to_number)
        
        message = client.messages.create(
            from_=settings.TWILIO_PHONE_NUMBER,
            to=to_number,
            body=message_body
        )
        
        return {
            'success': True,
            'sid': message.sid,
            'status': message.status,
            'error_message': ''
        }
    except Exception as e:
        return {
            'success': False,
            'sid': '',
            'status': 'failed',
            'error_message': str(e)
        }


def format_payment_message(customer_name, bill_month, amount, payment_link, units=None, bill_date=None, due_date=None):
    """
    Format payment reminder message with bill details
    
    Args:
        customer_name: Customer name
        bill_month: Billing month
        amount: Payment amount
        payment_link: Payment URL
        units: Units consumed (optional)
        bill_date: Bill date (optional)
        due_date: Due date (optional)
    
    Returns:
        str: Formatted message
    """
    message = f"""🔔 *Electricity Bill Notification*

Hello {customer_name},

Your electricity bill for {bill_month} is ready."""
    
    if bill_date:
        message += f"\n📅 Bill Date: {bill_date}"
    
    if due_date:
        message += f"\n⏰ Due Date: {due_date}"
    
    if units and float(units) > 0:
        message += f"""

⚡ Units Consumed: {float(units):.0f} units
💰 Amount Due: ₹{float(amount):.2f}"""
    else:
        message += f"""

💰 Amount Due: ₹{float(amount):.2f}"""
    
    message += f"""

👉 *Pay Now:*
{payment_link}

✅ Click the link above to make a secure payment.

Thank you! 🙏"""
    
    return message.strip()


def send_payment_link_whatsapp(bill_data, payment_link, total_amount=None):
    """
    Send payment link via WhatsApp with bill details
    
    Args:
        bill_data: Dict with bill information (name, mobile, amount, billing_month, etc.)
        payment_link: Payment URL
        total_amount: Total calculated amount (optional, overrides bill outstanding)
    
    Returns:
        dict: Send status
    """
    # Calculate units if readings are available
    units = None
    current_reading = bill_data.get('current_reading', 0)
    previous_reading = bill_data.get('previous_reading', 0)
    
    if current_reading and previous_reading:
        try:
            units = max(0, float(current_reading) - float(previous_reading))
        except (ValueError, TypeError):
            units = None
    
    # Use provided total_amount or fall back to outstanding
    try:
        amount = float(total_amount) if total_amount is not None else float(bill_data.get('outstanding', 0))
    except (ValueError, TypeError):
        amount = 0.0
    
    mobile = bill_data.get('mobile_number', '')
    
    # Validate mobile number
    if not mobile:
        return {
            'success': False,
            'sid': '',
            'status': 'failed',
            'error_message': 'Mobile number is required'
        }
    
    # Check if using WhatsApp templates
    if getattr(settings, 'TWILIO_USE_TEMPLATE', False) and getattr(settings, 'TWILIO_CONTENT_SID', None):
        # Use template mode
        # Template variables format depends on your specific template
        # Adjust based on your template structure
        content_variables = {
            "1": bill_data.get('name', 'Customer'),
            "2": bill_data.get('billing_month', ''),
            "3": f"₹{amount:.2f}",
            "4": payment_link
        }
        
        return send_whatsapp_message(
            to_number=mobile,
            message_body='',  # Not used in template mode
            use_template=True,
            content_sid=settings.TWILIO_CONTENT_SID,
            content_variables=content_variables
        )
    else:
        # Use plain text mode with detailed bill information
        message = format_payment_message(
            customer_name=bill_data.get('name', 'Customer'),
            bill_month=bill_data.get('billing_month', ''),
            amount=amount,
            payment_link=payment_link,
            units=units,
            bill_date=bill_data.get('bill_date'),
            due_date=bill_data.get('due_date')
        )
        
        return send_whatsapp_message(
            to_number=mobile, 
            message_body=message
        )


def send_bulk_payment_links(bills_data, payment_links):
    """
    Send payment links to multiple customers
    
    Args:
        bills_data: List of bill data dictionaries
        payment_links: Dict mapping bill_id to payment_link
    
    Returns:
        list: Results for each message sent
    """
    results = []
    
    for bill in bills_data:
        bill_id = bill.get('id')
        payment_link = payment_links.get(str(bill_id), '')  # Convert to string to handle different ID types
        
        if payment_link:
            result = send_payment_link_whatsapp(bill, payment_link)
            result['bill_id'] = bill_id
            result['customer_name'] = bill.get('name', 'Unknown')
            result['mobile'] = bill.get('mobile_number', '')
            results.append(result)
        else:
            results.append({
                'success': False,
                'bill_id': bill_id,
                'customer_name': bill.get('name', 'Unknown'),
                'status': 'failed',
                'error_message': 'No payment link found for this bill'
            })
    
    # Optional: Add summary statistics
    success_count = sum(1 for r in results if r.get('success'))
    failed_count = len(results) - success_count
    
    if results:
        results.append({
            'summary': True,
            'total': len(results),
            'success': success_count,
            'failed': failed_count,
            'success_rate': f"{(success_count/len(results)*100):.1f}%" if results else "0%"
        })
    
    return results


def get_message_status(message_sid):
    """
    Get the status of a sent message
    
    Args:
        message_sid: Twilio Message SID
    
    Returns:
        dict: Message status details
    """
    try:
        client = get_twilio_client()
        message = client.messages(message_sid).fetch()
        
        return {
            'success': True,
            'sid': message.sid,
            'status': message.status,
            'direction': message.direction,
            'date_sent': message.date_sent,
            'error_code': message.error_code,
            'error_message': message.error_message
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }