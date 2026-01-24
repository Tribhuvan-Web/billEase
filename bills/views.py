from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.conf import settings
from .db_utils import (
    get_all_bills, get_bill_by_id, create_bill, 
    update_bill, delete_bill, search_bills, verify_admin,
    update_outstanding_for_unpaid_bills
)
from .payment_utils import (
    create_payment_order, verify_payment_signature,
    generate_payment_link
)
from .messaging_utils import send_payment_link_whatsapp, send_bulk_payment_links
from .models import Payment, MessageLog
import json
from datetime import datetime


# Helper function to format billing month
def format_billing_month(month_str):
    """Convert YYYY-MM format to Mon-YYYY format"""
    try:
        if not month_str:
            return ''
        # Parse the month string
        date_obj = datetime.strptime(month_str, '%Y-%m')
        # Format as Mon-YYYY
        return date_obj.strftime('%b-%Y')
    except:
        return month_str


# Authentication Views

def login_view(request):
    """Admin login view"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        # Verify admin credentials using direct SQL
        admin = verify_admin(email, password)
        
        if admin:
            # Set session
            request.session['admin_id'] = admin['id']
            request.session['admin_email'] = admin['email']
            request.session['admin_role'] = admin['role']
            messages.success(request, 'Login successful!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid email or password')
    
    return render(request, 'bills/login.html')


def logout_view(request):
    """Admin logout view"""
    request.session.flush()
    messages.success(request, 'Logged out successfully!')
    return redirect('login')


# Dashboard and Bill Views

def is_admin_logged_in(request):
    """Check if admin is logged in"""
    return 'admin_id' in request.session


def admin_required(view_func):
    """Decorator to require admin login"""
    def wrapper(request, *args, **kwargs):
        if not is_admin_logged_in(request):
            messages.warning(request, 'Please login to continue')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def dashboard(request):
    """Main dashboard view showing all bills"""
    search_query = request.GET.get('search', '')
    
    if search_query:
        bills = search_bills(search_query)
    else:
        bills = get_all_bills()
    
    # Calculate statistics and amount to pay for each bill
    pending_count = 0
    paid_count = 0
    
    for bill in bills:
        # Format billing month
        bill['billing_month_formatted'] = format_billing_month(bill.get('billing_month', ''))
        
        # Calculate units consumed
        units_consumed = bill.get('current_reading', 0) - bill.get('previous_reading', 0)
        
        # Calculate amount (rate per kWh = 8.5)
        # Amount Calculation Formula:
        # - Units Consumed = Current Reading - Previous Reading
        # - Amount This Month = Units Consumed × 8.5
        # - Outstanding = Previous unpaid balance (accumulates if not paid)
        # - Total Amount to Pay = Outstanding + Amount This Month
        rate_per_unit = 8.5
        calculated_amount = units_consumed * rate_per_unit
        
        # Outstanding is separate (previous unpaid amount)
        outstanding = bill.get('outstanding', 0)
        
        # Amount to be paid this month (only the calculated amount for current month)
        bill['amount_this_month'] = calculated_amount
        bill['outstanding_amount'] = outstanding
        bill['total_amount_to_pay'] = outstanding + calculated_amount
        
        # Count status
        if bill.get('status') == 'pending':
            pending_count += 1
        elif bill.get('status') == 'paid':
            paid_count += 1
    
    context = {
        'bills': bills,
        'search_query': search_query,
        'pending_count': pending_count,
        'paid_count': paid_count,
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/dashboard.html', context)


@admin_required
def bill_detail(request, bill_id):
    """View single bill details"""
    bill = get_bill_by_id(bill_id)
    
    if not bill:
        messages.error(request, 'Bill not found')
        return redirect('dashboard')
    
    context = {
        'bill': bill,
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/bill_detail.html', context)


@admin_required
def bill_create(request):
    """Create new bill"""
    if request.method == 'POST':
        try:
            data = {
                'name': request.POST.get('name'),
                'address': request.POST.get('address'),
                'previous_reading': float(request.POST.get('previous_reading')),
                'current_reading': float(request.POST.get('current_reading')),
                'mobile_number': request.POST.get('mobile_number'),
                'email': request.POST.get('email'),
                'comments': request.POST.get('comments', ''),
                'outstanding': float(request.POST.get('outstanding', 0.0)),
                'billing_month': request.POST.get('billing_month'),
                'status': request.POST.get('status', 'pending')
            }
            
            bill_id = create_bill(data)
            messages.success(request, f'Bill created successfully! ID: {bill_id}')
            return redirect('dashboard')
        except Exception as e:
            messages.error(request, f'Error creating bill: {str(e)}')
    
    context = {
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/bill_form.html', context)


@admin_required
def bill_edit(request, bill_id):
    """Edit existing bill"""
    bill = get_bill_by_id(bill_id)
    
    if not bill:
        messages.error(request, 'Bill not found')
        return redirect('dashboard')
    
    if request.method == 'POST':
        try:
            data = {
                'name': request.POST.get('name'),
                'address': request.POST.get('address'),
                'previous_reading': float(request.POST.get('previous_reading')),
                'current_reading': float(request.POST.get('current_reading')),
                'mobile_number': request.POST.get('mobile_number'),
                'email': request.POST.get('email'),
                'comments': request.POST.get('comments', ''),
                'outstanding': float(request.POST.get('outstanding', 0.0)),
                'billing_month': request.POST.get('billing_month'),
                'status': request.POST.get('status', 'pending')
            }
            
            update_bill(bill_id, data)
            messages.success(request, 'Bill updated successfully!')
            return redirect('bill_detail', bill_id=bill_id)
        except Exception as e:
            messages.error(request, f'Error updating bill: {str(e)}')
    
    context = {
        'bill': bill,
        'edit_mode': True,
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/bill_form.html', context)


@admin_required
def bill_delete(request, bill_id):
    """Delete bill"""
    if request.method == 'POST':
        try:
            delete_bill(bill_id)
            messages.success(request, 'Bill deleted successfully!')
        except Exception as e:
            messages.error(request, f'Error deleting bill: {str(e)}')
    
    return redirect('dashboard')


@admin_required
def refresh_payment_stats(request):
    """
    Refresh payment statistics by checking payment status from database.
    Also updates outstanding amounts for unpaid bills.
    
    Outstanding Amount Logic:
    - When a bill is not paid in a month, the amount accumulates
    - New Outstanding = Previous Outstanding + (Units Consumed × Rate)
    - Formula: outstanding = previous_outstanding + ((current_reading - previous_reading) × 8.5)
    - This ensures unpaid amounts carry forward to the next billing cycle
    """
    try:
        # First, update outstanding amounts for unpaid bills from previous months
        update_outstanding_for_unpaid_bills(rate_per_unit=8.5)
        
        # Get all payments and update bill status based on payment status
        from .models import Payment
        from .db_utils import get_all_bills, update_bill
        
        updated_count = 0
        bills = get_all_bills()
        
        for bill in bills:
            # Check if there are any successful payments for this bill
            payments = Payment.objects.filter(bill_id=bill['id'], status='paid')
            
            if payments.exists() and bill.get('status') != 'paid':
                # Update bill status to paid
                bill_data = {
                    'name': bill['name'],
                    'address': bill['address'],
                    'previous_reading': bill['previous_reading'],
                    'current_reading': bill['current_reading'],
                    'mobile_number': bill['mobile_number'],
                    'email': bill['email'],
                    'comments': bill.get('comments', ''),
                    'outstanding': 0.0,  # Clear outstanding if paid
                    'billing_month': bill['billing_month'],
                    'status': 'paid'
                }
                update_bill(bill['id'], bill_data)
                updated_count += 1
        
        if updated_count > 0:
            messages.success(request, f'Payment stats refreshed! {updated_count} bill(s) updated to paid status. Outstanding amounts updated for unpaid bills.')
        else:
            messages.info(request, 'Payment stats refreshed! All bills are up to date. Outstanding amounts updated for unpaid bills.')
            
    except Exception as e:
        messages.error(request, f'Error refreshing payment stats: {str(e)}')
    
    return redirect('dashboard')


# Home page
def home(request):
    """Home page"""
    if is_admin_logged_in(request):
        return redirect('dashboard')
    return redirect('login')


# Excel Import
@admin_required
def import_excel(request):
    """Import bills from Excel file"""
    if request.method == 'POST':
        try:
            import pandas as pd
            import io
            import json
            
            # Check if file was uploaded
            if 'excel_file' not in request.FILES:
                messages.error(request, 'No file uploaded')
                return redirect('import_excel')
            
            excel_file = request.FILES['excel_file']
            
            # Validate file extension
            if not excel_file.name.endswith(('.xlsx', '.xls')):
                messages.error(request, 'Invalid file format. Please upload an Excel file (.xlsx or .xls)')
                return redirect('import_excel')
            
            # Read Excel file
            df = pd.read_excel(excel_file)
            
            # Required columns mapping (Excel header -> DB field)
            column_mapping = {
                'Name': 'name',
                'Address': 'address',
                'Previous Reading': 'previous_reading',
                'Current Reading': 'current_reading',
                'Mobile Number': 'mobile_number',
                'Email': 'email',
                'Comments': 'comments',
                'Outstanding': 'outstanding'
            }
            
            # Validate required columns
            missing_columns = [col for col in column_mapping.keys() if col not in df.columns]
            if missing_columns:
                messages.error(request, f'Missing required columns: {", ".join(missing_columns)}')
                return redirect('import_excel')
            
            # Get billing month from request or use current month
            from datetime import datetime
            billing_month = request.POST.get('billing_month', datetime.now().strftime('%Y-%m'))
            
            # Check for duplicates first if this is initial upload
            if request.POST.get('confirm_duplicates') != 'true':
                from .db_utils import check_duplicate_bill
                duplicates = []
                
                for index, row in df.iterrows():
                    name = str(row['Name']).strip()
                    address = str(row['Address']).strip()
                    previous_reading = float(row.get('Previous Reading', 0))
                    
                    existing = check_duplicate_bill(name, address, previous_reading)
                    if existing:
                        duplicates.append({
                            'row': index + 2,
                            'name': name,
                            'address': address,
                            'previous_reading': previous_reading
                        })
                
                # If duplicates found, return JSON for popup
                if duplicates and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'duplicates_found': True,
                        'duplicates': duplicates,
                        'total_rows': len(df)
                    })
            
            # Get rows to skip from request (if user chose to skip duplicates)
            skip_rows = set()
            if request.POST.get('skip_rows'):
                skip_rows = set(json.loads(request.POST.get('skip_rows')))
            
            # Import data
            success_count = 0
            error_count = 0
            errors = []
            
            for index, row in df.iterrows():
                # Skip if user chose not to import this row
                if index in skip_rows:
                    continue
                    
                try:
                    # Prepare bill data
                    bill_data = {
                        'name': str(row['Name']).strip(),
                        'address': str(row['Address']).strip(),
                        'previous_reading': float(row.get('Previous Reading', 0)),
                        'current_reading': float(row['Current Reading']),
                        'mobile_number': str(row['Mobile Number']).strip(),
                        'email': str(row['Email']).strip(),
                        'comments': str(row.get('Comments', '')).strip() if pd.notna(row.get('Comments')) else '',
                        'outstanding': float(row.get('Outstanding', 0)),
                        'billing_month': billing_month,
                        'status': 'pending' if float(row.get('Outstanding', 0)) > 0 else 'paid'
                    }
                    
                    # Create bill using direct SQL
                    create_bill(bill_data)
                    success_count += 1
                    
                except Exception as e:
                    error_count += 1
                    errors.append(f"Row {index + 2}: {str(e)}")
            
            # Show results
            if success_count > 0:
                messages.success(request, f'Successfully imported {success_count} bills!')
            if error_count > 0:
                error_msg = f'{error_count} rows failed. Errors: ' + '; '.join(errors[:5])
                if len(errors) > 5:
                    error_msg += f' ... and {len(errors) - 5} more'
                messages.warning(request, error_msg)
            
            return redirect('dashboard')
            
        except Exception as e:
            messages.error(request, f'Error processing Excel file: {str(e)}')
            return redirect('import_excel')
    
    # GET request - show upload form
    context = {
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/import_excel.html', context)


# Payment Views

@admin_required
def send_payment_links(request):
    """View to select bills and send payment links via WhatsApp"""
    if request.method == 'POST':
        try:
            # Get selected bill IDs
            selected_bill_ids = request.POST.getlist('bill_ids')
            
            if not selected_bill_ids:
                messages.warning(request, 'Please select at least one bill')
                return redirect('send_payment_links')
            
            results = []
            success_count = 0
            error_count = 0
            
            for bill_id in selected_bill_ids:
                try:
                    bill = get_bill_by_id(int(bill_id))
                    if not bill:
                        results.append({
                            'bill_id': bill_id,
                            'customer': 'Unknown',
                            'status': 'error',
                            'message': 'Bill not found in database'
                        })
                        error_count += 1
                        continue
                    
                    # Calculate total amount: (current_reading - previous_reading) + outstanding
                    current_reading = float(bill.get('current_reading', 0)) # type: ignore
                    previous_reading = float(bill.get('previous_reading', 0)) # type: ignore
                    outstanding = float(bill.get('outstanding', 0)) # type: ignore
                    
                    # Calculate units consumed
                    units_consumed = max(0, current_reading - previous_reading)
                    
                    # Total amount to pay
                    total_amount = (units_consumed *8.5)+outstanding;
                    
                    # Check if bill has amount to pay
                    if total_amount <= 0:
                        results.append({
                            'bill_id': bill_id,
                            'customer': bill.get('name'),
                            'status': 'skipped',
                            'message': 'No outstanding amount to pay'
                        })
                        continue
                    
                    # Check if an unpaid payment link already exists for this bill
                    existing_payment = Payment.objects.filter(
                        bill_id=bill_id,
                        status__in=['created', 'pending']
                    ).order_by('-created_at').first()
                    
                    if existing_payment and existing_payment.payment_link:
                        # Reuse existing payment link
                        payment = existing_payment
                        payment_link = existing_payment.payment_link
                        
                        # Update amount if it changed
                        if existing_payment.amount != total_amount:
                            existing_payment.amount = total_amount
                            existing_payment.save()
                    else:
                        # Create new Razorpay payment link
                        customer_info = {
                            'name': bill.get('name'),
                            'mobile': bill.get('mobile_number'),
                            'email': bill.get('email')
                        }
                        
                        payment_result = create_payment_order(
                            amount=total_amount,
                            bill_id=bill_id,
                            customer_info=customer_info
                        )
                        
                        if not payment_result.get('success'):
                            results.append({
                                'bill_id': bill_id,
                                'customer': bill.get('name'),
                                'status': 'failed',
                                'message': f"Payment link creation failed: {payment_result.get('error')}"
                            })
                            error_count += 1
                            continue
                        
                        # Get the payment link URL from the API response
                        payment_link = payment_result['payment_link_url']
                        
                        # Save payment record with calculated amount
                        # Use payment_link_id as the unique identifier (order_id may be empty for payment links)
                        payment = Payment.objects.create(
                            bill_id=bill_id,
                            razorpay_order_id=payment_result['payment_link_id'],
                            amount=total_amount,
                            currency='INR',
                            status='created',
                            customer_name=bill.get('name'),
                            customer_mobile=bill.get('mobile_number'),
                            customer_email=bill.get('email'),
                            payment_link=payment_link,
                        )
                    
                    # Send WhatsApp message with calculated total amount
                    whatsapp_result = send_payment_link_whatsapp(
                        bill, 
                        payment_link,
                        total_amount=total_amount
                    )
                    
                    # Log message
                    MessageLog.objects.create(
                        bill_id=bill_id,
                        payment_id=payment.id,  
                        recipient_mobile=bill.get('mobile_number'),
                        recipient_name=bill.get('name'),
                        message_type='whatsapp',
                        message_body=f"Payment link for bill {bill_id}",
                        twilio_sid=whatsapp_result.get('sid', ''),
                        status='sent' if whatsapp_result.get('success') else 'failed',
                        error_message=whatsapp_result.get('error_message', '')
                    )
                    
                    # Update payment record
                    if whatsapp_result.get('success'):
                        payment.whatsapp_sent = True
                        payment.whatsapp_sent_at = datetime.now()
                        payment.save()
                        
                        results.append({
                            'bill_id': bill_id,
                            'customer': bill.get('name'),
                            'status': 'success',
                            'message': 'Payment link sent successfully'
                        })
                        success_count += 1
                    else:
                        results.append({
                            'bill_id': bill_id,
                            'customer': bill.get('name'),
                            'status': 'failed',
                            'message': f"WhatsApp send failed: {whatsapp_result.get('error_message')}"
                        })
                        error_count += 1
                
                except Exception as e:
                    # Get bill name if possible
                    try:
                        bill = get_bill_by_id(int(bill_id))
                        customer_name = bill.get('name', 'Unknown') if bill else 'Unknown'
                    except:
                        customer_name = 'Unknown'
                    
                    results.append({
                        'bill_id': bill_id,
                        'customer': customer_name,
                        'status': 'error',
                        'message': f'Error: {str(e)}'
                    })
                    error_count += 1
            
            # Show summary
            if success_count > 0:
                messages.success(request, f'Successfully sent payment links to {success_count} customers!')
            if error_count > 0:
                messages.warning(request, f'{error_count} messages failed to send')
            
            # Store results in session for display
            request.session['send_results'] = results
            
            return redirect('send_payment_links_results')
            
        except Exception as e:
            messages.error(request, f'Error sending payment links: {str(e)}')
            return redirect('send_payment_links')
    
    # GET request - show bill selection
    bills = get_all_bills()
    
    # Calculate totals for each bill and filter bills with amounts to pay
    pending_bills = []
    for bill in bills:
        current_reading = float(bill.get('current_reading', 0))
        previous_reading = float(bill.get('previous_reading', 0))
        outstanding = float(bill.get('outstanding', 0))
        
        units = max(0, current_reading - previous_reading)
        total_amount = units + outstanding
        
        if total_amount > 0:
            bill['units_consumed'] = units
            bill['total_amount'] = total_amount
            pending_bills.append(bill)
    
    context = {
        'bills': pending_bills,
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/send_payment_links.html', context)


@admin_required
def send_payment_links_results(request):
    """Show results of sending payment links"""
    results = request.session.get('send_results', [])
    
    # Calculate counts for display
    success_count = sum(1 for r in results if r.get('status') == 'success')
    failed_count = sum(1 for r in results if r.get('status') in ['failed', 'error'])
    skipped_count = sum(1 for r in results if r.get('status') == 'skipped')
    
    context = {
        'results': results,
        'success_count': success_count,
        'failed_count': failed_count,
        'skipped_count': skipped_count,
        'admin_email': request.session.get('admin_email')
    }
    return render(request, 'bills/send_results.html', context)


def payment_page(request, order_id):
    """Public payment page for customers"""
    try:
        # Get payment details
        payment = Payment.objects.get(razorpay_order_id=order_id)
        bill = get_bill_by_id(payment.bill_id)
        
        if not bill:
            return HttpResponse('Bill not found', status=404)
        
        context = {
            'payment': payment,
            'bill': bill,
            'razorpay_key_id': settings.RAZORPAY_KEY_ID
        }
        return render(request, 'bills/payment_page.html', context)
        
    except Payment.DoesNotExist:
        return HttpResponse('Payment not found', status=404)


@csrf_exempt
def payment_callback(request):
    """Handle Razorpay payment callback from Payment Links (GET) or Payment Page (POST)"""
    
    # Payment Links API sends GET request with these parameters
    if request.method == 'GET':
        try:
            razorpay_payment_id = request.GET.get('razorpay_payment_id')
            razorpay_payment_link_id = request.GET.get('razorpay_payment_link_id')
            razorpay_payment_link_reference_id = request.GET.get('razorpay_payment_link_reference_id')
            razorpay_payment_link_status = request.GET.get('razorpay_payment_link_status')
            razorpay_signature = request.GET.get('razorpay_signature')
            
            # Log the callback for debugging
            print(f"Payment callback received: status={razorpay_payment_link_status}, payment_id={razorpay_payment_id}")
            print(f"Reference ID: {razorpay_payment_link_reference_id}, Link ID: {razorpay_payment_link_id}")
            
            if razorpay_payment_link_status == 'paid' and razorpay_payment_id:
                # Find payment record by reference_id (bill_id) or payment_link_id
                payment = None
                if razorpay_payment_link_reference_id:
                    # Extract bill_id from reference_id (format: bill_17_1234567890)
                    bill_id_str = razorpay_payment_link_reference_id.replace('bill_', '').split('_')[0]
                    try:
                        bill_id = int(bill_id_str)
                        payment = Payment.objects.filter(bill_id=bill_id).order_by('-created_at').first()
                        print(f"Found payment by reference ID: bill_id={bill_id}, payment={payment}")
                    except (ValueError, TypeError):
                        print(f"Could not parse bill_id from reference_id: {razorpay_payment_link_reference_id}")
                        pass
                
                if not payment and razorpay_payment_link_id:
                    # Try to find by payment_link_id (stored in razorpay_order_id field)
                    try:
                        payment = Payment.objects.get(razorpay_order_id=razorpay_payment_link_id)
                        print(f"Found payment by payment_link_id: {razorpay_payment_link_id}")
                    except Payment.DoesNotExist:
                        print(f"Payment not found by payment_link_id: {razorpay_payment_link_id}")
                        pass
                
                if payment:
                    print(f"Updating payment status to paid for bill_id={payment.bill_id}")
                    # Update payment record
                    payment.razorpay_payment_id = razorpay_payment_id
                    payment.razorpay_signature = razorpay_signature or ''
                    payment.status = 'paid'
                    payment.save()
                    
                    # Get the bill details
                    bill = get_bill_by_id(payment.bill_id)
                    if bill:
                        # Calculate what the new outstanding should be
                        current_reading = float(bill.get('current_reading', 0))
                        previous_reading = float(bill.get('previous_reading', 0))
                        units_consumed = max(0, current_reading - previous_reading)
                        units_amount = units_consumed * 8.5
                        old_outstanding = float(bill.get('outstanding', 0))
                        
                        # Total amount that was due
                        total_due = units_amount + old_outstanding
                        
                        # Amount paid
                        amount_paid = float(payment.amount)
                        
                        # Calculate new outstanding (if payment is less than total due)
                        new_outstanding = max(0, total_due - amount_paid)
                        
                        print(f"Bill calculation: units={units_consumed}, units_amount={units_amount}, old_outstanding={old_outstanding}")
                        print(f"Total due={total_due}, amount_paid={amount_paid}, new_outstanding={new_outstanding}")
                        
                        # Update bill status
                        if new_outstanding == 0:
                            update_bill(payment.bill_id, {'status': 'paid', 'outstanding': 0})
                            print(f"Bill {payment.bill_id} marked as PAID")
                        else:
                            update_bill(payment.bill_id, {'outstanding': new_outstanding})
                            print(f"Bill {payment.bill_id} outstanding updated to {new_outstanding}")
                    
                    return render(request, 'bills/payment_success.html', {
                        'payment': payment,
                        'bill': bill
                    })
                else:
                    print("Payment record not found!")
                    return render(request, 'bills/payment_failed.html', {
                        'error': 'Payment record not found'
                    })
            else:
                return render(request, 'bills/payment_failed.html', {
                    'error': f'Payment not completed. Status: {razorpay_payment_link_status}'
                })
                
        except Exception as e:
            print(f"Error in payment callback: {str(e)}")
            import traceback
            traceback.print_exc()
            return render(request, 'bills/payment_failed.html', {
                'error': str(e)
            })
    
    # Handle POST requests from custom payment page
    elif request.method == 'POST':
        try:
            # Get payment details from POST data
            razorpay_order_id = request.POST.get('razorpay_order_id')
            razorpay_payment_id = request.POST.get('razorpay_payment_id')
            razorpay_signature = request.POST.get('razorpay_signature')
            
            # Verify signature
            is_valid = verify_payment_signature(
                razorpay_order_id,
                razorpay_payment_id,
                razorpay_signature
            )
            
            if is_valid:
                # Update payment record
                payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
                payment.razorpay_payment_id = razorpay_payment_id
                payment.razorpay_signature = razorpay_signature
                payment.status = 'paid'
                payment.save()
                
                # Get the bill details
                bill = get_bill_by_id(payment.bill_id)
                if bill:
                    # Calculate what the new outstanding should be
                    current_reading = float(bill.get('current_reading', 0))
                    previous_reading = float(bill.get('previous_reading', 0))
                    units_consumed = max(0, current_reading - previous_reading)
                    units_amount = units_consumed * 8.5
                    old_outstanding = float(bill.get('outstanding', 0))
                    
                    # Total amount that was due
                    total_due = units_amount + old_outstanding
                    
                    # Amount paid
                    amount_paid = float(payment.amount)
                    
                    # Calculate new outstanding (if payment is less than total due)
                    new_outstanding = max(0, total_due - amount_paid)
                    
                    # Update bill status
                    if new_outstanding == 0:
                        update_bill(payment.bill_id, {'status': 'paid', 'outstanding': 0})
                    else:
                        update_bill(payment.bill_id, {'outstanding': new_outstanding})
                
                return render(request, 'bills/payment_success.html', {
                    'payment': payment,
                    'bill': bill
                })
            else:
                return render(request, 'bills/payment_failed.html', {
                    'error': 'Payment verification failed'
                })
                
        except Exception as e:
            return render(request, 'bills/payment_failed.html', {
                'error': str(e)
            })
    
    return HttpResponse('Invalid request', status=400)


@csrf_exempt
def payment_webhook(request):
    """Webhook endpoint for Razorpay payment status updates"""
    if request.method == 'POST':
        try:
            # Parse webhook data
            webhook_data = json.loads(request.body)
            
            # Verify webhook signature
            webhook_signature = request.headers.get('X-Razorpay-Signature')
            
            # Extract payment details
            event = webhook_data.get('event')
            payload = webhook_data.get('payload', {}).get('payment', {}).get('entity', {})
            
            if event == 'payment.captured':
                # Update payment record
                razorpay_payment_id = payload.get('id')
                razorpay_order_id = payload.get('order_id')
                
                try:
                    payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
                    payment.razorpay_payment_id = razorpay_payment_id
                    payment.status = 'paid'
                    payment.save()
                    
                    # Get the bill details and update status
                    if payment.bill_id:
                        bill = get_bill_by_id(payment.bill_id)
                        if bill:
                            # Calculate what the new outstanding should be
                            current_reading = float(bill.get('current_reading', 0))
                            previous_reading = float(bill.get('previous_reading', 0))
                            units_consumed = max(0, current_reading - previous_reading)
                            units_amount = units_consumed * 8.5
                            old_outstanding = float(bill.get('outstanding', 0))
                            
                            # Total amount that was due
                            total_due = units_amount + old_outstanding
                            
                            # Amount paid
                            amount_paid = float(payment.amount)
                            
                            # Calculate new outstanding
                            new_outstanding = max(0, total_due - amount_paid)
                            
                            # Update bill status
                            if new_outstanding == 0:
                                update_bill(payment.bill_id, {'status': 'paid', 'outstanding': 0})
                            else:
                                update_bill(payment.bill_id, {'outstanding': new_outstanding})
                    
                    return JsonResponse({'status': 'success'})
                except Payment.DoesNotExist:
                    return JsonResponse({'status': 'error', 'message': 'Payment not found'})
            
            return JsonResponse({'status': 'received'})
            
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)


@admin_required
def payment_history(request):
    """View to show all payment history"""
    from django.db import models as django_models
    
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    # Base query
    payments = Payment.objects.all()
    
    # Apply filters
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    if search_query:
        payments = payments.filter(
            django_models.Q(customer_name__icontains=search_query) |
            django_models.Q(customer_mobile__icontains=search_query) |
            django_models.Q(razorpay_order_id__icontains=search_query) |
            django_models.Q(razorpay_payment_id__icontains=search_query)
        )
    
    # Order by latest first
    payments = payments.order_by('-created_at')
    
    # Calculate statistics
    total_payments = payments.count()
    total_amount = sum(p.amount for p in payments)
    paid_payments = payments.filter(status='paid').count()
    pending_payments = payments.filter(status__in=['created', 'pending']).count()
    failed_payments = payments.filter(status='failed').count()
    
    context = {
        'payments': payments,
        'total_payments': total_payments,
        'total_amount': total_amount,
        'paid_payments': paid_payments,
        'pending_payments': pending_payments,
        'failed_payments': failed_payments,
        'status_filter': status_filter,
        'search_query': search_query,
        'admin_email': request.session.get('admin_email')
    }
    
    return render(request, 'bills/payment_history.html', context)


@admin_required
def bill_payment_history(request, bill_id):
    """View to show payment history for a specific bill"""
    bill = get_bill_by_id(bill_id)
    if not bill:
        messages.error(request, 'Bill not found')
        return redirect('dashboard')
    
    # Get all payments for this bill
    payments = Payment.objects.filter(bill_id=bill_id).order_by('-created_at')
    
    # Get message logs for this bill
    message_logs = MessageLog.objects.filter(bill_id=bill_id).order_by('-sent_at')
    
    context = {
        'bill': bill,
        'payments': payments,
        'message_logs': message_logs,
        'admin_email': request.session.get('admin_email')
    }
    
    return render(request, 'bills/bill_payment_history.html', context)


@admin_required
def check_payment_status(request, payment_id):
    """Manually check payment status from Razorpay and update database"""
    try:
        from .payment_utils import check_payment_status_from_razorpay
        
        payment = Payment.objects.get(id=payment_id)
        
        # Check status from Razorpay
        result = check_payment_status_from_razorpay(payment.razorpay_order_id)
        
        if result['success']:
            if result['status'] == 'paid' and payment.status != 'paid':
                # Update payment status
                payment.status = 'paid'
                if result.get('payments'):
                    # Get the first payment ID
                    payment.razorpay_payment_id = result['payments'][0].get('payment_id', '')
                payment.save()
                
                # Update bill status
                bill = get_bill_by_id(payment.bill_id)
                if bill:
                    current_reading = float(bill.get('current_reading', 0))
                    previous_reading = float(bill.get('previous_reading', 0))
                    units_consumed = max(0, current_reading - previous_reading)
                    units_amount = units_consumed * 8.5
                    old_outstanding = float(bill.get('outstanding', 0))
                    total_due = units_amount + old_outstanding
                    amount_paid = float(payment.amount)
                    new_outstanding = max(0, total_due - amount_paid)
                    
                    if new_outstanding == 0:
                        update_bill(payment.bill_id, {'status': 'paid', 'outstanding': 0})
                    else:
                        update_bill(payment.bill_id, {'outstanding': new_outstanding})
                
                messages.success(request, f'Payment status updated to PAID! Amount: ₹{result["amount_paid"]}')
            else:
                messages.info(request, f'Payment status: {result["status"].upper()}')
        else:
            messages.error(request, f'Error checking payment status: {result["error"]}')
            
    except Payment.DoesNotExist:
        messages.error(request, 'Payment not found')
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
    
    # Redirect back to the referring page
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


@admin_required
def check_payment_status(request, payment_id):
    """Manually check payment status from Razorpay and update database"""
    try:
        from .payment_utils import check_payment_status_from_razorpay
        
        payment = Payment.objects.get(id=payment_id)
        
        # Check status from Razorpay
        result = check_payment_status_from_razorpay(payment.razorpay_order_id)
        
        if result['success']:
            if result['status'] == 'paid' and payment.status != 'paid':
                # Update payment status
                payment.status = 'paid'
                if result.get('payments'):
                    # Get the first payment ID
                    payment.razorpay_payment_id = result['payments'][0].get('payment_id', '')
                payment.save()
                
                # Update bill status
                bill = get_bill_by_id(payment.bill_id)
                if bill:
                    current_reading = float(bill.get('current_reading', 0))
                    previous_reading = float(bill.get('previous_reading', 0))
                    units_consumed = max(0, current_reading - previous_reading)
                    units_amount = units_consumed * 8.5
                    old_outstanding = float(bill.get('outstanding', 0))
                    total_due = units_amount + old_outstanding
                    amount_paid = float(payment.amount)
                    new_outstanding = max(0, total_due - amount_paid)
                    
                    if new_outstanding == 0:
                        update_bill(payment.bill_id, {'status': 'paid', 'outstanding': 0})
                    else:
                        update_bill(payment.bill_id, {'outstanding': new_outstanding})
                
                messages.success(request, f'Payment status updated to PAID! Amount: ₹{result["amount_paid"]}')
            else:
                messages.info(request, f'Payment status: {result["status"].upper()}')
        else:
            messages.error(request, f'Error checking payment status: {result["error"]}')
            
    except Payment.DoesNotExist:
        messages.error(request, 'Payment not found')
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
    
    # Redirect back to the referring page
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))
