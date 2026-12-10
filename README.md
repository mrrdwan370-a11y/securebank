# SecureBank - online banking portal (Cybersecurity Basics, Option 2)

A demo banking portal built with Django for a Cybersecurity Basics course project.
It exists to be attacked on purpose: the repository contains the first build
(tag `v1-vulnerable`) and the hardened build (tag `v2-hardened`) that was
deployed, together with every scan report and test record.

**Every balance is fictional. There is no real bank, no real customer data and no
real money. All attacks were run against our own instance on 127.0.0.1.**

## What the application does

* **Public pages** - home, registration, sign-in, forgot password.
* **Customer dashboard** - balances, profile, transfer money, transaction history
  with search, receipt page, change password.
* **Bank administrator console** - customers (with enable/disable), accounts,
  transfers monitored, security page (failed sign-ins by address, audit log).

Two roles, and the difference is enforced on the server: a customer can only
reach their own accounts and receipts; the console is staff-only.

## Stack

Python 3.10, Django 5.2, SQLite (PostgreSQL ready), Bootstrap 5, Git/GitHub.
Attacker tools used in the assessment: sqlmap 1.10, OWASP ZAP 2.17.

## Run it locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py seed_demo
python3 manage.py runserver 127.0.0.1:8000
```

Demo accounts created by `seed_demo`:

| User | Password | Role |
| --- | --- | --- |
| omar | Passw0rd! | customer |
| sara | Passw0rd! | customer |
| karim | Passw0rd! | customer |
| admin | Admin@12345 | bank administrator (staff) |

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `SECUREBANK_SECRET_KEY` | generated into `instance/secret_key` (0600, not committed) | Django signing key |
| `SECUREBANK_DEBUG` | `0` | set to `1` only for local debugging |
| `SECUREBANK_ALLOWED_HOSTS` | `127.0.0.1,localhost` | comma separated host list |
| `SECUREBANK_CSRF_ORIGINS` | empty | comma separated trusted origins for HTTPS deployments |
| `SECUREBANK_HTTPS` | `0` | set to `1` behind HTTPS: secure cookies, HSTS, SSL redirect |
| `SECUREBANK_DB` | `db.sqlite3` | database path |

## Security work

The assessment and the fixes are written up in
`docs/SecureBank_Cybersecurity_Project.pdf` (and the editable `.docx`). The short
version:

| Finding | Fix |
| --- | --- |
| SQL injection in the login form and the transaction search | ORM with parameterised queries everywhere |
| IDOR on the receipt page | server-side ownership check, 404 for other customers |
| Transfer from another customer's account | source account matched against the signed-in user |
| Negative amount / non-existent destination | Decimal validation, destination must exist, one locked transaction |
| CSRF on the transfer form | CSRF token enforced on every form |
| Unlimited password guessing | lockout after five failures in fifteen minutes |
| Password change without the current password | current password required |
| Session survives sign-out, insecure cookie flags | session flushed on logout, HttpOnly/SameSite/Secure |
| Debug page and missing headers | DEBUG off, CSP, nosniff, frame DENY, referrer policy, HSTS |

Evidence lives in `docs/evidence/`: the ZAP reports before and after, the sqlmap
logs and dumps, the eleven manual attack records for both builds, and the
screenshots of every page.

## Repository tags

| Tag | State |
| --- | --- |
| `v1-vulnerable` | the first build, exactly as it was attacked |
| `v2-hardened` | the build after every fix, and the one that is deployed |
