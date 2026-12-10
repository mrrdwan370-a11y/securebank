from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import connection
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt

from accounts.views import client_ip

from .models import AuditLog, BankAccount, LoginAttempt, Transaction

staff_required = user_passes_test(lambda u: u.is_staff, login_url="/login/")


@login_required
def dashboard(request):
    accounts = request.user.accounts.all()
    total = accounts.aggregate(total=Sum("balance"))["total"] or Decimal("0.00")
    account_ids = [a.id for a in accounts]
    recent = Transaction.objects.filter(source_account_id__in=account_ids)[:8]
    incoming = Transaction.objects.filter(destination_account_id__in=account_ids)[:5]
    return render(
        request,
        "banking/dashboard.html",
        {"accounts": accounts, "total": total, "recent": recent, "incoming": incoming},
    )


@login_required
@csrf_exempt
def transfer(request):
    accounts = request.user.accounts.all()
    error = None
    receipt = None
    if request.method == "POST":
        from_id = request.POST.get("from_account", "")
        to_number = request.POST.get("to_account_number", "").strip()
        amount_raw = request.POST.get("amount", "0")
        description = request.POST.get("description", "").strip()

        # The account id comes from the browser and is trusted as-is.
        source = BankAccount.objects.get(pk=from_id)
        try:
            amount = Decimal(amount_raw)
        except InvalidOperation:
            amount = Decimal("0")

        if source.balance < amount:
            error = "Insufficient balance for this transfer."
        else:
            # Balance is read, changed in Python and written back.
            source.balance = source.balance - amount
            source.save()

            destination = BankAccount.objects.filter(account_number=to_number).first()
            if destination is not None:
                destination.balance = destination.balance + amount
                destination.save()

            receipt = Transaction.objects.create(
                source_account=source,
                destination_account=destination,
                destination_label=to_number,
                amount=amount,
                description=description,
                balance_after=source.balance,
            )
            AuditLog.objects.create(
                user=request.user,
                actor_label=request.user.username,
                action="transfer.sent",
                target=to_number,
                ip_address=client_ip(request),
                detail=f"{amount} EGP from {source.account_number}",
            )
    return render(
        request,
        "banking/transfer.html",
        {"accounts": accounts, "error": error, "receipt": receipt},
    )


@login_required
def transactions(request):
    q = request.GET.get("q", "").strip()
    to = request.GET.get("to", "").strip()
    account_ids = [a.id for a in request.user.accounts.all()]
    id_list = ",".join(str(i) for i in account_ids) or "0"
    clauses = ["t.source_account_id IN (" + id_list + ")"]
    if q:
        clauses.append("t.description LIKE '%" + q + "%'")
    if to:
        clauses.append("t.destination_label LIKE '%" + to + "%'")
    sql = (
        "SELECT t.id, t.reference, t.destination_label, t.amount, t.created_at, t.description "
        "FROM banking_transaction t WHERE " + " AND ".join(clauses) + " ORDER BY t.created_at DESC"
    )
    with connection.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
    return render(request, "banking/transactions.html", {"rows": rows, "q": q, "to": to})


@login_required
def transaction_detail(request, pk):
    # Any signed-in user can open any transaction id.
    tx = get_object_or_404(Transaction, pk=pk)
    return render(request, "banking/transaction_detail.html", {"tx": tx})


@login_required
@staff_required
def manage_dashboard(request):
    stats = {
        "customers": request.user.__class__.objects.filter(is_staff=False).count(),
        "accounts": BankAccount.objects.count(),
        "balance": BankAccount.objects.aggregate(total=Sum("balance"))["total"] or Decimal("0.00"),
        "transfers": Transaction.objects.count(),
        "failed_logins": LoginAttempt.objects.filter(success=False).count(),
    }
    recent_logins = LoginAttempt.objects.all()[:10]
    recent_transfers = Transaction.objects.all()[:10]
    return render(
        request,
        "manage/dashboard.html",
        {"stats": stats, "recent_logins": recent_logins, "recent_transfers": recent_transfers},
    )


@login_required
@staff_required
def manage_customers(request):
    customers = request.user.__class__.objects.filter(is_staff=False).order_by("-date_joined")
    if request.method == "POST":
        user_id = request.POST.get("user_id")
        customer = get_object_or_404(request.user.__class__, pk=user_id)
        customer.is_active = not customer.is_active
        customer.save()
        AuditLog.objects.create(
            user=request.user,
            actor_label=request.user.username,
            action="customer.status_changed",
            target=customer.username,
            ip_address=client_ip(request),
            detail="active" if customer.is_active else "disabled",
        )
        messages.success(request, f"{customer.username} is now {'active' if customer.is_active else 'disabled'}.")
        return redirect("/manage/customers/")
    return render(request, "manage/customers.html", {"customers": customers})


@login_required
@staff_required
def manage_accounts(request):
    accounts = BankAccount.objects.select_related("user").all()
    return render(request, "manage/accounts.html", {"accounts": accounts})


@login_required
@staff_required
def manage_transfers(request):
    transfers = Transaction.objects.select_related("source_account", "destination_account")[:100]
    return render(request, "manage/transfers.html", {"transfers": transfers})


@login_required
@staff_required
def manage_security(request):
    failed = LoginAttempt.objects.filter(success=False)[:50]
    suspicious = (
        LoginAttempt.objects.filter(success=False)
        .values("ip_address", "username_attempted")
        .order_by()
    )
    grouped = {}
    for row in suspicious:
        key = row["ip_address"]
        grouped.setdefault(key, {"count": 0, "usernames": set()})
        grouped[key]["count"] += 1
        grouped[key]["usernames"].add(row["username_attempted"])
    audits = AuditLog.objects.all()[:50]
    return render(
        request,
        "manage/security.html",
        {"failed": failed, "grouped": grouped, "audits": audits},
    )
