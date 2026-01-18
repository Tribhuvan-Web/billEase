from twilio.rest import Client
from django.conf import settings
import json
import re


def get_twilio_client():
    return Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


def normalize_phone_number(phone_number, country_code=None):
    if not phone_number:
        return ""
    
    cleaned = re.sub(r'[^\d+]', '', str(phone_number))
    
    if cleaned.startswith('+'):
        return cleaned
    
    if cleaned.startswith('00'):
        cleaned = '+' + cleaned[2:]
        return cleaned
    
    if country_code is None:
        country_code = getattr(settings, 'DEFAULT_COUNTRY_CODE', '91')
    
    if not cleaned.startswith(country_code):
        if cleaned.startswith('0'):
            cleaned = cleaned[1:]
        cleaned = f'+{country_code}{cleaned}'
    else:
        cleaned = f'+{cleaned}'
    
    return cleaned


def send_whatsapp_template(to_number, content_sid, content_variables):
    try:
        client = get_twilio_client()
        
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
        
        to_number = normalize_phone_number(to_number)
        
        if not to_number.startswith('whatsapp:'):
            to_whatsapp = f'whatsapp:{to_number}'
        else:
            to_whatsapp = to_number
        
        from_whatsapp = settings.TWILIO_WHATSAPP_NUMBER
        if not from_whatsapp.startswith('whatsapp:'):
            from_whatsapp = f'whatsapp:{from_whatsapp}'
        
        if isinstance(content_variables, dict):
            content_variables_json = json.dumps(content_variables)
        else:
            content_variables_json = str(content_variables)
        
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
    if use_template and content_sid:
        return send_whatsapp_template(to_number, content_sid, content_variables or {})

    try:
        client = get_twilio_client()

        if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN:
            return {
                'success': False,
                'sid': '',
                'status': 'failed',
                'error_message': 'Twilio credentials not configured in .env'
            }

        to_number = normalize_phone_number(to_number)
        
        if not to_number.startswith('whatsapp:'):
            to_whatsapp = f'whatsapp:{to_number}'
        else:
            to_whatsapp = to_number

        from_whatsapp = settings.TWILIO_WHATSAPP_NUMBER
        if not from_whatsapp.startswith('whatsapp:'):
            from_whatsapp = f'whatsapp:{from_whatsapp}'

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
    client = get_twilio_client()
    
    try:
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
    units = None
    current_reading = bill_data.get('current_reading', 0)
    previous_reading = bill_data.get('previous_reading', 0)
    
    if current_reading and previous_reading:
        try:
            units = max(0, float(current_reading) - float(previous_reading))
        except (ValueError, TypeError):
            units = None
    
    try:
        amount = float(total_amount) if total_amount is not None else float(bill_data.get('outstanding', 0))
    except (ValueError, TypeError):
        amount = 0.0
    
    mobile = bill_data.get('mobile_number', '')
    
    if not mobile:
        return {
            'success': False,
            'sid': '',
            'status': 'failed',
            'error_message': 'Mobile number is required'
        }
    
    if getattr(settings, 'TWILIO_USE_TEMPLATE', False) and getattr(settings, 'TWILIO_CONTENT_SID', None):
        content_variables = {
            "1": bill_data.get('name', 'Customer'),
            "2": bill_data.get('billing_month', ''),
            "3": f"₹{amount:.2f}",
            "4": payment_link
        }
        
        return send_whatsapp_message(
            to_number=mobile,
            message_body='',  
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