"""Prove the Secure cookie flag and the deployment checks with HTTPS enabled."""
import os
import subprocess

os.environ["SECUREBANK_HTTPS"] = "1"
os.environ["SECUREBANK_ALLOWED_HOSTS"] = "127.0.0.1,localhost,testserver,securebank-demo.pythonanywhere.com"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "securebank.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402

out = []
out.append("Settings with SECUREBANK_HTTPS=1")
for name in [
    "SESSION_COOKIE_SECURE",
    "CSRF_COOKIE_SECURE",
    "SESSION_COOKIE_HTTPONLY",
    "SESSION_COOKIE_SAMESITE",
    "SECURE_SSL_REDIRECT",
    "SECURE_HSTS_SECONDS",
    "SECURE_CONTENT_TYPE_NOSNIFF",
    "X_FRAME_OPTIONS",
    "SECURE_REFERRER_POLICY",
]:
    out.append(f"  {name} = {getattr(settings, name)}")

client = Client()
resp = client.get("/login/", secure=True)
out.append("")
out.append("GET /login/ over HTTPS - cookie attributes Django emitted:")
for name, morsel in resp.cookies.items():
    out.append(
        f"  {name}: secure={morsel['secure']} httponly={morsel['httponly']} "
        f"samesite={morsel['samesite']} path={morsel['path']}"
    )
for key, value in resp.items():
    if key.lower() == "set-cookie":
        out.append("  raw: " + value)

# now sign in over HTTPS and show the session cookie attributes
client2 = Client()
page = client2.get("/login/", secure=True)
import re
tok = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.content.decode()).group(1)
resp2 = client2.post(
    "/login/",
    {"csrfmiddlewaretoken": tok, "username": "omar", "password": "Passw0rd!"},
    secure=True,
)
out.append("")
out.append(f"POST /login/ over HTTPS - status {resp2.status_code}, redirect {resp2.headers.get('Location', '-')}")
for name, morsel in resp2.cookies.items():
    out.append(
        f"  {name}: secure={morsel['secure']} httponly={morsel['httponly']} "
        f"samesite={morsel['samesite']} max-age={morsel['max-age']}"
    )

body = "\n".join(out)
print(body)
open("/downloads/evidence/manual-after/12-https-cookie.txt", "w").write(body + "\n")

result = subprocess.run(
    ["python3", "manage.py", "check", "--deploy"],
    cwd="/downloads/securebank",
    capture_output=True,
    text=True,
    env={**os.environ, "SECUREBANK_HTTPS": "1"},
)
check_out = result.stdout + result.stderr
print(check_out)
open("/downloads/evidence/manual-after/13-deploy-check.txt", "w").write(check_out)
