"""Bounded ASGI benchmark on the isolated integration database."""

import resource
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from statistics import median
from time import perf_counter

from fastapi.testclient import TestClient
from test_content import staff as staff
from test_staff import Roles
from test_staff import admin as admin


def test_staff_reads(client: TestClient, admin: dict[str, str], staff: Roles) -> None:
    today = datetime.now(UTC).date()
    cases = [
        ("users", admin),
        ("questions?pool=practice", staff["editor"]),
        ("reviews", staff["reviewer"]),
        ("legal?kind=source", staff["editor"]),
        (f"events?start={today}&end={today}&offset=25", staff["auditor"]),
    ]

    def fetch(case: tuple[str, dict[str, str]]) -> float:
        path, headers = case
        start = perf_counter()
        response = client.get("admin/" + path, headers=headers)
        assert response.status_code == 200
        return 1000 * (perf_counter() - start)

    def report(label: str, times: list[float]) -> None:
        print(label, len(times), median(times), max(times), resource.getrusage(0).ru_maxrss)

    for case in cases:
        report(case[0].split("?")[0], [fetch(case) for _ in range(10)])
    with ThreadPoolExecutor(4) as pool:
        report("concurrent", list(pool.map(fetch, cases * 5)))
