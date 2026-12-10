from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from banking.models import AuditLog, BankAccount

from .models import User
from .security import lockout_remaining, record_attempt


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def home(request):
    return render(request, "home.html")


def register(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()[:150]
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")
        if not username or not password1:
            error = "Username and password are required."
        elif password1 != password2:
            error = "The two passwords do not match."
        elif User.objects.filter(username__iexact=username).exists():
            error = "That username is already taken."
        else:
            try:
                validate_password(password1, User(username=username))
            except ValidationError as exc:
                error = " ".join(exc.messages)
            if error is None:
                user = User.objects.create_user(
                    username=username,
                    email=request.POST.get("email", "").strip()[:254],
                    full_name=request.POST.get("full_name", "").strip()[:120],
                    phone=request.POST.get("phone", "").strip()[:30],
                    national_id=request.POST.get("national_id", "").strip()[:40],
                    address=request.POST.get("address", "").strip()[:200],
                    security_question=request.POST.get("security_question", "").strip()[:200],
                    security_answer=make_password(
                        request.POST.get("security_answer", "").strip().lower()
                    ),
                    password=password1,
                )
                account = BankAccount.objects.create(
                    user=user,
                    account_number="10" + str(user.id).zfill(8),
                    account_type="current",
                    balance=Decimal("5000.00"),
                )
                AuditLog.objects.create(
                    user=user,
                    actor_label=user.username,
                    action="account.created",
                    target=account.account_number,
                    ip_address=client_ip(request),
                    detail="Demo account opened with a fictional opening balance.",
                )
                login(request, user)
                return redirect("/dashboard/")
    return render(request, "accounts/register.html", {"error": error})


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("/dashboard/")
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()[:150]
        password = request.POST.get("password", "")
        ip = client_ip(request)

        remaining = lockout_remaining(username, ip)
        if remaining:
            record_attempt(username, ip, request.META.get("HTTP_USER_AGENT", ""), False)
            error = (
                "Too many failed sign-in attempts. This account is locked for "
                f"{remaining} more minute(s)."
            )
        else:
            user = authenticate(request, username=username, password=password)
            record_attempt(username, ip, request.META.get("HTTP_USER_AGENT", ""), user is not None)
            if user is None or not user.is_active:
                # One message for every failure: no user enumeration.
                error = "Invalid username or password."
            else:
                login(request, user)
                request.session.cycle_key()
                AuditLog.objects.create(
                    user=user,
                    actor_label=user.username,
                    action="auth.login",
                    target=user.username,
                    ip_address=ip,
                    detail="Successful sign-in.",
                )
                return redirect("/dashboard/")
    return render(request, "accounts/login.html", {"error": error})


def logout_view(request):
    if request.user.is_authenticated:
        AuditLog.objects.create(
            user=request.user,
            actor_label=request.user.username,
            action="auth.logout",
            target=request.user.username,
            ip_address=client_ip(request),
            detail="Session ended.",
        )
    logout(request)
    return redirect("/")


def forgot_password(request):
    error = None
    info = None
    stage = "email"
    question = None
    email = ""
    if request.method == "POST":
        email = request.POST.get("email", "").strip()[:254]
        answer = request.POST.get("answer", "")
        new_password = request.POST.get("new_password", "")
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            # Generic answer: do not reveal whether the address is registered.
            error = (
                "If that e-mail address belongs to an account, the security question "
                "is shown on the next screen. Check the address and try again."
            )
        else:
            question = user.security_question or "What is your favourite colour?"
            stage = "answer"
            if answer:
                if check_password(answer.strip().lower(), user.security_answer):
                    if not new_password:
                        error = "Enter a new password."
                    else:
                        try:
                            validate_password(new_password, user)
                        except ValidationError as exc:
                            error = " ".join(exc.messages)
                        if error is None:
                            user.set_password(new_password)
                            user.save(update_fields=["password"])
                            AuditLog.objects.create(
                                user=user,
                                actor_label=user.username,
                                action="password.reset",
                                target=user.username,
                                ip_address=client_ip(request),
                                detail="Password reset through the security question.",
                            )
                            info = "Your password has been changed. You can sign in now."
                            stage = "done"
                else:
                    error = "That answer does not match our records."
    return render(
        request,
        "accounts/forgot_password.html",
        {"error": error, "info": info, "stage": stage, "question": question, "email": email},
    )


@login_required
def profile(request):
    user = request.user
    info = None
    if request.method == "POST":
        user.full_name = request.POST.get("full_name", "").strip()[:120]
        user.email = request.POST.get("email", "").strip()[:254]
        user.phone = request.POST.get("phone", "").strip()[:30]
        user.address = request.POST.get("address", "").strip()[:200]
        user.save(update_fields=["full_name", "email", "phone", "address"])
        AuditLog.objects.create(
            user=user,
            actor_label=user.username,
            action="profile.updated",
            target=user.username,
            ip_address=client_ip(request),
        )
        info = "Your profile has been saved."
    return render(request, "accounts/profile.html", {"info": info})


@login_required
def change_password(request):
    user = request.user
    error = None
    info = None
    if request.method == "POST":
        current = request.POST.get("current_password", "")
        new_password = request.POST.get("new_password", "")
        confirm = request.POST.get("confirm_password", "")
        if not check_password(current, user.password):
            error = "Your current password is not correct."
        elif new_password != confirm:
            error = "The two new passwords do not match."
        else:
            try:
                validate_password(new_password, user)
            except ValidationError as exc:
                error = " ".join(exc.messages)
            if error is None:
                user.set_password(new_password)
                user.save(update_fields=["password"])
                update_session_auth_hash(request, user)
                AuditLog.objects.create(
                    user=user,
                    actor_label=user.username,
                    action="password.changed",
                    target=user.username,
                    ip_address=client_ip(request),
                )
                info = "Your password has been changed."
    return render(request, "accounts/change_password.html", {"error": error, "info": info})
