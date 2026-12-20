"""Explicit isolated HTTP import benchmark. Invoke only against disposable cp_test."""

import json
import resource
import time
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from test_bulk import PARAMS, PRE, RUN, TEMPLATES
from test_content import staff as staff


def test_benchmark(client: TestClient, staff: dict[str, dict[str, str]]) -> None:
    examples = json.loads((TEMPLATES / "example.json").read_bytes())["items"]
    for count in (100, 1000, 10000):
        timings = [0.0, 0.0]
        size = 0
        prefix = "synthetic8d-" + uuid4().hex[:10]
        cpu = time.process_time()
        for start in range(0, count, 500):
            docs: list[dict[str, Any]] = []
            for n in range(start, min(start + 500, count), 10):
                docs.extend(
                    json.loads(json.dumps(examples).replace("synthetic8d-example", f"{prefix}-{n}"))
                )
            raw = json.dumps(dict(schema_version=1, items=docs), ensure_ascii=False).encode()
            size += len(raw)
            params = PARAMS.copy()
            for i, path in enumerate([PRE, RUN]):
                begin = time.perf_counter()
                r = client.post(
                    path,
                    params=params,
                    headers=staff["editor"] | {"Content-Type": "application/json"},
                    content=raw,
                )
                timings[i] += time.perf_counter() - begin
                assert r.status_code == 200 and r.json()["outcome"] == ["validated", "completed"][i]
                params["confirmation"] = r.json()["id"]
        print(
            "MEASURE",
            count,
            size,
            *timings,
            time.process_time() - cpu,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )
