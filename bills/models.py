from django.db import models


class ElectricityBill(models.Model):
    """
    Django Model for Electricity Bills
    Note: We're using direct SQL queries via db_utils.py for data operations
    This model is kept for Django migrations and admin interface
    """
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=200)
    previous_reading = models.FloatField(default=0.0)
    current_reading = models.FloatField(default=0.0)  # you may want this too

    mobile_number = models.CharField(max_length=15)
    email = models.EmailField(max_length=120)
    comments = models.TextField(blank=True, default='')
    outstanding = models.FloatField(default=0.0)
    billing_month = models.CharField(max_length=20, blank=True, default='')
    status = models.CharField(max_length=20, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'electricity_bills'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.billing_month}"


class AdminUser(models.Model):
    """
    Admin users for authentication
    """
    email = models.EmailField(max_length=120, unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=20, default='admin')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'admin_users'

    def __str__(self):
        return self.email


class Payment(models.Model):
    """
    Payment records for electricity bills
    Note: razorpay_order_id field stores the payment_link_id from Razorpay Payment Links API
    """
    bill_id = models.IntegerField()
    razorpay_order_id = models.CharField(max_length=100, unique=True)  # Stores payment_link_id
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=200, blank=True, null=True)
    amount = models.FloatField()
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, default='created')  # created, paid, failed
    customer_name = models.CharField(max_length=100)
    customer_mobile = models.CharField(max_length=15)
    customer_email = models.EmailField(max_length=120)
    payment_link = models.URLField(max_length=500, blank=True)
    qr_code_path = models.CharField(max_length=300, blank=True)
    whatsapp_sent = models.BooleanField(default=False)
    whatsapp_sent_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']

    def __str__(self):
        return f"Payment {self.razorpay_order_id} - {self.status}"


class MessageLog(models.Model):
    """
    Log of WhatsApp/SMS messages sent
    """
    bill_id = models.IntegerField()
    payment_id = models.IntegerField(blank=True, null=True)
    recipient_mobile = models.CharField(max_length=15)
    recipient_name = models.CharField(max_length=100)
    message_type = models.CharField(max_length=20)  # whatsapp, sms
    message_body = models.TextField()
    twilio_sid = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20)  # sent, failed, delivered
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'message_logs'
        ordering = ['-sent_at']

    def __str__(self):
        return f"{self.message_type} to {self.recipient_mobile} - {self.status}"
