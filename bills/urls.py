from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/refresh-stats/', views.refresh_payment_stats, name='refresh_payment_stats'),
    path('bills/create/', views.bill_create, name='bill_create'),
    path('bills/<int:bill_id>/', views.bill_detail, name='bill_detail'),
    path('bills/<int:bill_id>/edit/', views.bill_edit, name='bill_edit'),
    path('bills/<int:bill_id>/delete/', views.bill_delete, name='bill_delete'),
    path('bills/import/', views.import_excel, name='import_excel'),
    
    # Payment URLs
    path('bills/send-payment-links/', views.send_payment_links, name='send_payment_links'),
    path('bills/send-payment-links/results/', views.send_payment_links_results, name='send_payment_links_results'),
    path('bills/payment/<str:order_id>/', views.payment_page, name='payment_page'),
    path('payment/callback/', views.payment_callback, name='payment_callback'),  # Razorpay callback
    path('payment-history/', views.payment_history, name='payment_history'),
    path('bills/<int:bill_id>/payment-history/', views.bill_payment_history, name='bill_payment_history'),
    path('payment/<int:payment_id>/check-status/', views.check_payment_status, name='check_payment_status'),
]
