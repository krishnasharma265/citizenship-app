"""Run explicitly in the isolated test environment."""

import resource
import statistics
import time
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from test_staff import populate

from citizenpath.bootstrap import catalog
from citizenpath.infrastructure.reporting import dashboard


def test_performance(client: TestClient) -> None:
    assert isinstance(client.app, FastAPI) and client.portal
    work = client.app.state.unit_of_work

    async def run() -> None:
        now = datetime(2042, 6, 1, 12, tzinfo=UTC)
        async with work() as tx:
            await populate(tx.session, now, 5000)
            c = catalog(tx, testing=True)
            for days in (7, 30, 90):
                measurements = []
                cpu = time.process_time()
                for _ in range(11):
                    begin = time.perf_counter()
                    data = await dashboard(c, days, now)
                    measurements.append(1000 * (time.perf_counter() - begin))
                    assert data["metrics"]["mock_pass_pct"] == 50
                print(
                    "MEASURE",
                    days,
                    measurements[0],
                    statistics.median(measurements[1:]),
                    max(measurements[1:]),
                    time.process_time() - cpu,
                    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                )

    client.portal.call(run)
