from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("transfer/", views.transfer, name="transfer"),
    path("transactions/", views.transactions, name="transactions"),
    path("transactions/<int:pk>/", views.transaction_detail, name="transaction_detail"),
    path("manage/", views.manage_dashboard, name="manage_dashboard"),
    path("manage/customers/", views.manage_customers, name="manage_customers"),
    path("manage/accounts/", views.manage_accounts, name="manage_accounts"),
    path("manage/transfers/", views.manage_transfers, name="manage_transfers"),
    path("manage/security/", views.manage_security, name="manage_security"),
]
