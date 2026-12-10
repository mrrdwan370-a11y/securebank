"""Create the demo users, accounts and transfers used in the project."""
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from banking.models import AuditLog, BankAccount, LoginAttempt, Transaction


class Command(BaseCommand):
    help = "Seed the SecureBank demo data (fictional balances only)."

    def handle(self, *args, **options):
        if User.objects.filter(username="admin").exists():
            self.stdout.write("Demo data already present.")
            return

        admin = User.objects.create(
            username="admin",
            email="admin@securebank.demo",
            full_name="Nour Hassan",
            phone="+201000000001",
            is_staff=True,
            is_superuser=True,
            password=make_password("Admin@12345"),
        )
        customers = [
            ("omar", "Omar Radwan", "omar@example.com", "+201027127189", "Cairo", "12000.00"),
            ("sara", "Sara Adel", "sara@example.com", "+201000000003", "Giza", "8400.00"),
            ("karim", "Karim Fouad", "karim@example.com", "+201000000004", "Alexandria", "3200.00"),
        ]
        accounts = {}
        for username, full_name, email, phone, address, balance in customers:
            user = User.objects.create(
                username=username,
                email=email,
                full_name=full_name,
                phone=phone,
                address=address,
                national_id="2900101120" + str(User.objects.count()).zfill(5),
                security_question="What is your favourite colour?",
                security_answer=make_password("blue"),
                password=make_password("Passw0rd!"),
            )
            accounts[username] = BankAccount.objects.create(
                user=user,
                account_number="10" + str(user.id).zfill(8),
                account_type="current",
                balance=Decimal(balance),
            )

        pairs = [
            ("omar", "sara", "1200.00", "Monthly rent share"),
            ("sara", "omar", "450.00", "Dinner split"),
            ("karim", "omar", "300.00", "Concert ticket"),
            ("omar", "karim", "275.50", "Phone bill"),
            ("sara", "karim", "120.00", "Books"),
        ]
        for src, dst, amount, note in pairs:
            source = accounts[src]
            destination = accounts[dst]
            amount = Decimal(amount)
            source.balance -= amount
            source.save()
            destination.balance += amount
            destination.save()
            Transaction.objects.create(
                source_account=source,
                destination_account=destination,
                destination_label=destination.account_number,
                amount=amount,
                description=note,
                balance_after=source.balance,
            )
        for i in range(3):
            LoginAttempt.objects.create(
                username_attempted="admin",
                ip_address="127.0.0.1",
                user_agent="seed",
                success=False,
            )
        AuditLog.objects.create(
            user=admin, actor_label="admin", action="demo.seeded", target="database",
            detail="Demo customers, accounts and transfers created.",
        )
        self.stdout.write(self.style.SUCCESS("Demo data created."))
