from statistics import median
from time import perf_counter
from uuid import uuid4

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError

from fleetapp.models import Vehicle


class Command(BaseCommand):
    help = "Compare loading vehicle rows from the database with Redis cache reads."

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

        load_vehicles = lambda: list(Vehicle.objects.all().order_by("-created_date"))
        uncached_ms = []
        for _ in range(runs):
            started = perf_counter()
            vehicles = load_vehicles()
            uncached_ms.append((perf_counter() - started) * 1000)

        key = f"vehicle-list-benchmark:{uuid4().hex}"
        cache.set(key, vehicles, timeout=30)
        if cache.get(key) is None:
            raise CommandError("Could not read the vehicle list back from Redis.")

        cached_ms = []
        for _ in range(runs):
            started = perf_counter()
            result = cache.get(key)
            cached_ms.append((perf_counter() - started) * 1000)
            if result is None:
                raise CommandError("Vehicle list disappeared from Redis during the run.")

        cache.delete(key)
        before = median(uncached_ms)
        after = median(cached_ms)
        reduction = ((before - after) / before * 100) if before else 0

        self.stdout.write(f"Cache backend: {backend}")
        self.stdout.write(f"Vehicle rows: {len(vehicles)}")
        self.stdout.write(f"Runs per measurement: {runs}")
        self.stdout.write(f"Database vehicle-list median: {before:.2f} ms")
        self.stdout.write(f"Redis vehicle-list cache-hit median: {after:.2f} ms")
        self.stdout.write(f"Measured data-load time reduction: {reduction:.1f}%")
        self.stdout.write(
            "Measurement covers vehicle data loading, not template rendering or browser/network latency."
        )