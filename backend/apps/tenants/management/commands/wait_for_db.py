"""
KAVAN v6.0 — wait_for_db Management Command
============================================================
Polls the default database until a connection is established.
Used by Docker entrypoint to ensure the API container starts
only after PostgreSQL is ready.

Usage:
    python manage.py wait_for_db
    python manage.py wait_for_db --timeout 60 --poll-interval 2
"""

import time

from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.db.utils import OperationalError


class Command(BaseCommand):
    help = "Waits for the database to become available before proceeding."

    def add_arguments(self, parser):
        parser.add_argument(
            "--timeout",
            type=int,
            default=60,
            help="Maximum number of seconds to wait for the database (default: 60).",
        )
        parser.add_argument(
            "--poll-interval",
            type=float,
            default=2.0,
            help="Seconds between each connection attempt (default: 2).",
        )

    def handle(self, *args, **options):
        timeout = options["timeout"]
        poll_interval = options["poll_interval"]
        elapsed = 0.0

        self.stdout.write(
            self.style.WARNING(
                f"[wait_for_db] Waiting for database (timeout={timeout}s, interval={poll_interval}s)..."
            )
        )

        while elapsed < timeout:
            try:
                db_conn = connections["default"]
                db_conn.ensure_connection()
                self.stdout.write(
                    self.style.SUCCESS(
                        f"[wait_for_db] Database is available after {elapsed:.1f}s."
                    )
                )
                return
            except OperationalError as e:
                self.stdout.write(
                    f"[wait_for_db] Not ready yet ({elapsed:.1f}s elapsed): {e}"
                )
                time.sleep(poll_interval)
                elapsed += poll_interval

        raise CommandError(
            f"[wait_for_db] Database did not become available within {timeout} seconds. "
            "Check that PostgreSQL is running and DB_HOST / DB_PORT are correctly configured."
        )
