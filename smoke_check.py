"""
Green Nest smoke check  -  run from the project folder (where manage.py is):

    .\\.venv\\Scripts\\Activate.ps1
    python smoke_check.py

It uses a throw-away TEST database, so your db.sqlite3 is never touched.
It does NOT need to know your model fields: it crawls every URL that takes
no arguments as four kinds of visitor (anonymous, buyer, seller, admin),
then follows every internal link found on the pages that load.

Paste the full output back to me and I'll turn it into a fix list.
"""
import os
import re
import sys
import traceback

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "green_nest.settings.dev")
sys.path.insert(0, os.getcwd())

import django

django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client
from django.test.runner import DiscoverRunner
from django.test.utils import setup_test_environment
from django.urls import URLPattern, URLResolver, get_resolver

setup_test_environment()
settings.ALLOWED_HOSTS = ["*"]

HREF = re.compile(r'href="([^"#][^"]*)"')
DEAD = re.compile(r'href="#"')


def walk(patterns, prefix=""):
    for p in patterns:
        route = prefix + str(p.pattern)
        if isinstance(p, URLResolver):
            yield from walk(p.url_patterns, route)
        elif isinstance(p, URLPattern):
            yield route, p


def main():
    runner = DiscoverRunner(verbosity=0, interactive=False)
    old_config = runner.setup_databases()
    try:
        run()
    finally:
        runner.teardown_databases(old_config)


def make_user(User, name, **extra):
    fields = {f.name for f in User._meta.get_fields()}
    kwargs = {"username": name, "password": "Pass12345!", "email": f"{name}@example.com"}
    if "role" in fields and "role" in extra:
        kwargs["role"] = extra["role"]
    try:
        return User.objects.create_user(**kwargs)
    except Exception as exc:  # noqa
        print(f"  ! could not create {name}: {exc}")
        return None


def run():
    print("=== seed ===")
    try:
        call_command("seed_data", verbosity=0)
        print("seed_data OK")
    except Exception as exc:
        print("seed_data FAILED:", exc)

    User = get_user_model()
    make_user(User, "buyer1", role="buyer")
    make_user(User, "seller1", role="seller")
    try:
        User.objects.create_superuser("admin1", "admin1@example.com", "Pass12345!")
    except Exception as exc:
        print("  ! could not create admin:", exc)

    personas = {"anonymous": None, "buyer": "buyer1", "seller": "seller1", "admin": "admin1"}

    urls = []
    skipped = []
    for route, pat in walk(get_resolver().url_patterns):
        clean = route.replace("^", "").replace("$", "")
        if "<" in clean or "(?P" in clean or "admin/" == clean[:6] and clean != "admin/":
            skipped.append(clean)
            continue
        if "logout" in clean:
            continue
        urls.append("/" + clean.lstrip("/"))
    urls = sorted(set(urls))
    print(f"\n=== crawl: {len(urls)} argument-free URLs x {len(personas)} visitors ===")
    print(f"(skipped {len(skipped)} URLs that need an id/slug)")

    errors, ok, redirects, forbidden, notfound = [], 0, 0, 0, 0
    pages = {}
    for who, username in personas.items():
        c = Client(raise_request_exception=False)
        if username:
            c.login(username=username, password="Pass12345!")
        for url in urls:
            try:
                r = c.get(url)
            except Exception as exc:
                errors.append((who, url, f"EXC {exc}"))
                continue
            code = r.status_code
            if code >= 500:
                errors.append((who, url, code))
            elif code == 200:
                ok += 1
                body = r.content.decode("utf-8", "ignore")
                pages.setdefault(url, body)
            elif code in (301, 302):
                redirects += 1
            elif code in (401, 403):
                forbidden += 1
            elif code == 404:
                notfound += 1
                errors.append((who, url, 404))
    print(f"200 OK: {ok} | redirects: {redirects} | 401/403: {forbidden} | 404: {notfound}")

    print("\n=== server errors / unexpected 404s on argument-free URLs ===")
    if not errors:
        print("none")
    for who, url, code in errors:
        print(f"  [{who:9}] {url} -> {code}")

    print("\n=== link check (internal hrefs found on pages that loaded) ===")
    c = Client(raise_request_exception=False)
    c.login(username="admin1", password="Pass12345!")
    seen, bad, dead_hash = set(), [], {}
    for page_url, body in pages.items():
        n = len(DEAD.findall(body))
        if n:
            dead_hash[page_url] = n
        for href in HREF.findall(body):
            if not href.startswith("/") or href.startswith("//"):
                continue
            href = href.split("#")[0]
            if href in seen or href.startswith(("/static/", "/media/")):
                continue
            seen.add(href)
            try:
                code = c.get(href).status_code
            except Exception:
                code = "EXC"
            if code == "EXC" or code >= 400:
                bad.append((page_url, href, code))
    print(f"checked {len(seen)} distinct internal links")
    for page_url, href, code in bad:
        print(f"  BAD {code}: {href}   (found on {page_url})")
    if not bad:
        print("no broken internal links")
    print("\npages containing placeholder href=\"#\" links:")
    for page_url, n in dead_hash.items():
        print(f"  {page_url}: {n}")
    if not dead_hash:
        print("  none")

    print("\n=== Django system check ===")
    try:
        call_command("check", verbosity=1)
    except Exception as exc:
        print("check FAILED:", exc)

    print("\n=== pending model changes without a migration? ===")
    try:
        call_command("makemigrations", "--check", "--dry-run", verbosity=1)
    except SystemExit as exc:
        print("makemigrations --check exit code:", exc.code, "(non-zero = models and migrations are out of sync)")
    except Exception as exc:
        print("makemigrations check FAILED:", exc)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
