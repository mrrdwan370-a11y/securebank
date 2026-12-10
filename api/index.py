"""WSGI entry point for Vercel.

Vercel's Python runtime has a read-only filesystem apart from /tmp, so the demo
database is created there on the first request and seeded with the demo data.
Every balance is fictional; this is a course demo, not a real bank.
"""
import os
import pathlib
import sys

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "securebank.settings")
os.environ.setdefault("SECUREBANK_DB", "/tmp/securebank.sqlite3")
os.environ.setdefault("SECUREBANK_DEBUG", "0")
os.environ.setdefault("SECUREBANK_HTTPS", "1")
os.environ.setdefault("SECUREBANK_ALLOWED_HOSTS", ".vercel.app,127.0.0.1,localhost")
os.environ.setdefault("SECUREBANK_CSRF_ORIGINS", "https://*.vercel.app")

import django  # noqa: E402
from django.core.management import call_command  # noqa: E402

django.setup()


def _prepare_database():
    db_path = pathlib.Path(os.environ["SECUREBANK_DB"])
    if db_path.exists():
        return
    try:
        call_command("migrate", verbosity=0, interactive=False)
        call_command("seed_demo", verbosity=0)
    except Exception:  # a concurrent cold start may be creating it
        pass


_prepare_database()

from django.core.wsgi import get_wsgi_application  # noqa: E402

app = get_wsgi_application()
