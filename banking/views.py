from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.views import client_ip

from .models import AuditLog, BankAccount, LoginAttempt, Transaction

staff_required = user_passes_test(lambda u: u.is_staff, login_url="/login/")

MAX_TRANSFER = Decimal("1000000.00")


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
def transfer(request):
    accounts = request.user.accounts.filter(status="active")
    error = None
    receipt = None
    if request.method == "POST":
        from_id = request.POST.get("from_account", "")
        to_number = request.POST.get("to_account_number", "").strip()[:20]
        amount_raw = request.POST.get("amount", "").strip()
        description = request.POST.get("description", "").strip()[:200]

        # The account id comes from the browser, so it is matched against the
        # signed-in customer's own accounts before anything else happens.
        source = accounts.filter(pk=from_id).first() if from_id.isdigit() else None
        if source is None:
            error = "Choose one of your own accounts."
        else:
            try:
                amount = Decimal(amount_raw)
            except (InvalidOperation, ValueError):
                amount = None
            if amount is None:
                error = "Enter a valid amount."
            elif amount <= 0:
                error = "Enter an amount greater than zero."
            elif amount.as_tuple().exponent < -2:
                error = "Use at most two decimal places."
            elif amount > MAX_TRANSFER:
                error = "The maximum single transfer is 1,000,000.00 EGP."
            elif not to_number:
                error = "Enter the destination account number."

        if error is None:
            # One database transaction: either both balances move and the
            # receipt is written, or nothing changes at all.
            with transaction.atomic():
                source = BankAccount.objects.select_for_update().get(pk=source.pk)
                destination = (
                    BankAccount.objects.select_for_update()
                    .filter(account_number=to_number, status="active")
                    .first()
                )
                if destination is None:
                    error = "No active SecureBank account has that number."
                elif destination.pk == source.pk:
                    error = "Choose a different destination account."
                elif source.balance < amount:
                    error = "Insufficient balance for this transfer."
                else:
                    source.balance = source.balance - amount
                    source.save(update_fields=["balance"])
                    destination.balance = destination.balance + amount
                    destination.save(update_fields=["balance"])
                    receipt = Transaction.objects.create(
                        source_account=source,
                        destination_account=destination,
                        destination_label=destination.account_number,
                        amount=amount,
                        description=description,
                        balance_after=source.balance,
                    )
                    AuditLog.objects.create(
                        user=request.user,
                        actor_label=request.user.username,
                        action="transfer.sent",
                        target=destination.account_number,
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
    q = request.GET.get("q", "").strip()[:100]
    to = request.GET.get("to", "").strip()[:20]
    queryset = Transaction.objects.filter(
        Q(source_account__user=request.user) | Q(destination_account__user=request.user)
    ).distinct()
    if q:
        queryset = queryset.filter(Q(description__icontains=q) | Q(reference__icontains=q))
    if to:
        queryset = queryset.filter(destination_label__icontains=to)
    rows = [
        (t.id, t.reference, t.destination_label, t.amount, t.created_at, t.description)
        for t in queryset.order_by("-created_at")[:100]
    ]
    return render(request, "banking/transactions.html", {"rows": rows, "q": q, "to": to})


@login_required
def transaction_detail(request, pk):
    tx = get_object_or_404(
        Transaction.objects.select_related("source_account__user", "destination_account"), pk=pk
    )
    owns = tx.source_account.user_id == request.user.id or (
        tx.destination_account is not None and tx.destination_account.user_id == request.user.id
    )
    if not owns and not request.user.is_staff:
        # 404 rather than 403: do not confirm that the receipt exists.
        raise Http404("Transaction not found")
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
        user_id = request.POST.get("user_id", "")
        customer = get_object_or_404(request.user.__class__, pk=user_id) if user_id.isdigit() else None
        if customer is None or customer.is_staff:
            messages.error(request, "That customer could not be found.")
            return redirect("/manage/customers/")
        customer.is_active = not customer.is_active
        customer.save(update_fields=["is_active"])
        AuditLog.objects.create(
            user=request.user,
            actor_label=request.user.username,
            action="customer.status_changed",
            target=customer.username,
            ip_address=client_ip(request),
            detail="active" if customer.is_active else "disabled",
        )
        messages.success(
            request, f"{customer.username} is now {'active' if customer.is_active else 'disabled'}."
        )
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
    grouped = {}
    for row in LoginAttempt.objects.filter(success=False).values("ip_address", "username_attempted"):
        entry = grouped.setdefault(row["ip_address"], {"count": 0, "usernames": set()})
        entry["count"] += 1
        entry["usernames"].add(row["username_attempted"])
    audits = AuditLog.objects.all()[:50]
    return render(
        request,
        "manage/security.html",
        {"failed": failed, "grouped": grouped, "audits": audits},
    )
