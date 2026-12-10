from decimal import Decimal

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.db import connection
from django.shortcuts import redirect, render

from banking.models import AuditLog, BankAccount, LoginAttempt

from .models import User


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
        username = request.POST.get("username", "").strip()
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")
        if not username or not password1:
            error = "Username and password are required."
        elif password1 != password2:
            error = "The two passwords do not match."
        elif User.objects.filter(username=username).exists():
            error = "That username is already taken."
        else:
            user = User.objects.create(
                username=username,
                email=request.POST.get("email", "").strip(),
                full_name=request.POST.get("full_name", "").strip(),
                phone=request.POST.get("phone", "").strip(),
                national_id=request.POST.get("national_id", "").strip(),
                address=request.POST.get("address", "").strip(),
                security_question=request.POST.get("security_question", "").strip(),
                security_answer=request.POST.get("security_answer", "").strip(),
                password=make_password(password1),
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


def login_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        ip = client_ip(request)

        # The username is pasted straight into the SQL statement.
        query = "SELECT id, username, password FROM accounts_user WHERE username = '" + username + "'"
        row = None
        with connection.cursor() as cursor:
            cursor.execute(query)
            row = cursor.fetchone()

        user = None
        if row is None:
            error = "No account found with that username."
        else:
            user = User.objects.get(pk=row[0])
            if not check_password(password, row[2]):
                error = "Incorrect password for that account."
                user = None
            elif not user.is_active:
                error = "This account has been disabled by the bank."
                user = None

        LoginAttempt.objects.create(
            username_attempted=username[:150],
            ip_address=ip,
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
            success=user is not None,
        )
        if user is not None:
            login(request, user)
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
    response = redirect("/")
    response.delete_cookie("sessionid")
    return response


def forgot_password(request):
    error = None
    info = None
    stage = "email"
    question = None
    email = request.GET.get("email", "")
    if request.method == "POST":
        email = request.POST.get("email", "")
        answer = request.POST.get("answer", "")
        new_password = request.POST.get("new_password", "")
        # The e-mail address is pasted straight into the SQL statement.
        query = "SELECT id FROM accounts_user WHERE email = '" + email + "'"
        with connection.cursor() as cursor:
            cursor.execute(query)
            row = cursor.fetchone()
        if row is None:
            error = "There is no account registered with that e-mail address."
        else:
            user = User.objects.get(pk=row[0])
            question = user.security_question or "What is your favourite colour?"
            stage = "answer"
            if answer:
                if answer.strip().lower() == (user.security_answer or "").strip().lower():
                    if new_password:
                        user.password = make_password(new_password)
                        user.save()
                        info = "Your password has been changed. You can sign in now."
                        stage = "done"
                    else:
                        error = "Enter a new password."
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
        user.full_name = request.POST.get("full_name", "").strip()
        user.email = request.POST.get("email", "").strip()
        user.phone = request.POST.get("phone", "").strip()
        user.address = request.POST.get("address", "").strip()
        user.save()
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
        new_password = request.POST.get("new_password", "")
        confirm = request.POST.get("confirm_password", "")
        if not new_password:
            error = "Enter a new password."
        elif new_password != confirm:
            error = "The two passwords do not match."
        else:
            user.password = make_password(new_password)
            user.save()
            info = "Your password has been changed."
            AuditLog.objects.create(
                user=user,
                actor_label=user.username,
                action="password.changed",
                target=user.username,
                ip_address=client_ip(request),
            )
    return render(request, "accounts/change_password.html", {"error": error, "info": info})
