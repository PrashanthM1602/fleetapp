from statistics import median
from time import perf_counter
from uuid import uuid4

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.test import RequestFactory

from fleetapp.views import dashboard_counts


class Command(BaseCommand):
    help = "Compare dashboard-count database calculation time with Redis cache-hit time."

    def add_arguments(self, parser):
        parser.add_argument("--runs", type=int, default=20)

    def handle(self, *args, **options):
        runs = options["runs"]
        if runs < 3:
            raise CommandError("Use at least 3 runs for a meaningful median.")

        backend = settings.CACHES["default"]["BACKEND"]
        if backend != "django.core.cache.backends.redis.RedisCache":
            raise CommandError(
                "Redis is not the active cache backend. Set REDIS_URL and rerun."
            )

        probe_key = f"redis-benchmark-probe-{uuid4().hex}"
        cache.set(probe_key, "ok", timeout=10)
        if cache.get(probe_key) != "ok":
            raise CommandError("Redis cache probe failed.")
        cache.delete(probe_key)

        uncached_view = getattr(dashboard_counts, "__wrapped__", None)
        if uncached_view is None:
            raise CommandError("Could not access the uncached dashboard view.")

        request = RequestFactory().get(
            f"/dashboard-counts/?redis_benchmark={uuid4().hex}",
            HTTP_HOST="127.0.0.1"
        )

        uncached_ms = []
        for _ in range(runs):
            started = perf_counter()
            response = uncached_view(request)
            uncached_ms.append((perf_counter() - started) * 1000)
            if response.status_code != 200:
                raise CommandError(
                    f"Uncached dashboard view returned HTTP {response.status_code}."
                )

        # Prime the response cache, then time repeated requests for the same URL.
        dashboard_counts(request)
        cached_ms = []
        for _ in range(runs):
            started = perf_counter()
            response = dashboard_counts(request)
            cached_ms.append((perf_counter() - started) * 1000)
            if response.status_code != 200:
                raise CommandError(
                    f"Cached dashboard view returned HTTP {response.status_code}."
                )

        before = median(uncached_ms)
        after = median(cached_ms)
        change = ((before - after) / before * 100) if before else 0

        self.stdout.write(f"Cache backend: {backend}")
        self.stdout.write(f"Runs per measurement: {runs}")
        self.stdout.write(f"Uncached dashboard count median: {before:.2f} ms")
        self.stdout.write(f"Redis cache-hit median: {after:.2f} ms")
        self.stdout.write(f"Measured time reduction: {change:.1f}%")
        self.stdout.write(
            "Measurement compares the view calculation with a warmed cached response; "
            "it excludes browser/network latency."
        )