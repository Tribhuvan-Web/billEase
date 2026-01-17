"""
Script to fix duplicate payment records with empty razorpay_order_id
Run this once to clean up existing database issues
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'electricity_system.settings')
django.setup()

from bills.models import Payment

def fix_duplicate_payments():
    """
    Fix duplicate payment records with empty razorpay_order_id
    Keep the most recent one and delete older duplicates
    """
    # Find all payments with empty razorpay_order_id
    duplicate_payments = Payment.objects.filter(razorpay_order_id='')
    
    print(f"Found {duplicate_payments.count()} payments with empty razorpay_order_id")
    
    if duplicate_payments.count() == 0:
        print("No duplicate payments found. Database is clean!")
        return
    
    # Group by bill_id to handle duplicates per bill
    bill_ids = duplicate_payments.values_list('bill_id', flat=True).distinct()
    
    deleted_count = 0
    for bill_id in bill_ids:
        bill_payments = duplicate_payments.filter(bill_id=bill_id).order_by('-created_at')
        
        if bill_payments.count() > 1:
            # Keep the most recent one
            keep_payment = bill_payments.first()
            old_payments = bill_payments.exclude(id=keep_payment.id)
            
            print(f"Bill {bill_id}: Keeping payment {keep_payment.id}, deleting {old_payments.count()} older duplicates")
            
            for old_payment in old_payments:
                print(f"  - Deleting payment {old_payment.id} (created: {old_payment.created_at})")
                old_payment.delete()
                deleted_count += 1
    
    print(f"\nCleanup complete! Deleted {deleted_count} duplicate payment records.")
    
    # Show remaining payments with empty razorpay_order_id
    remaining = Payment.objects.filter(razorpay_order_id='')
    if remaining.count() > 0:
        print(f"\nWarning: {remaining.count()} payments still have empty razorpay_order_id.")
        print("These should be fixed manually or deleted if they're invalid.")
        for payment in remaining:
            print(f"  - Payment ID: {payment.id}, Bill ID: {payment.bill_id}, Status: {payment.status}")
    else:
        print("\nAll duplicate payments cleaned up successfully!")

if __name__ == '__main__':
    print("=" * 60)
    print("FIXING DUPLICATE PAYMENT RECORDS")
    print("=" * 60)
    fix_duplicate_payments()
    print("=" * 60)
