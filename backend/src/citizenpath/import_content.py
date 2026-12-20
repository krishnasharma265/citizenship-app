"""Validate content locally or submit to the authenticated editorial API."""

import argparse
import getpass
import json
from http.client import HTTPConnection, HTTPSConnection
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import ValidationError

from citizenpath.modules.administration.imports import MAX_BYTES
from citizenpath.modules.administration.public import Bundle, unique_fields


def read_file(path: Path) -> tuple[bytes, Bundle]:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("File exceeds 2 MiB")
    return raw, Bundle.model_validate(
        json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    )


def load_bundle(path: Path) -> Bundle:
    return read_file(path)[1]


def send(bundle: Bundle, origin: str, dry_run: bool, body: bytes) -> None:
    url = urlsplit(origin)
    if not url.hostname or url.username or url.path or url.fragment or url.query:
        raise SystemExit("Expected an origin without a path")
    conn: HTTPConnection
    if url.scheme == "https":
        conn = HTTPSConnection(url.netloc, timeout=45)
    elif url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1"}:
        conn = HTTPConnection(url.netloc, timeout=45)
    else:
        raise SystemExit("HTTPS is required outside loopback")
    token = getpass.getpass("Editor access JWT: ")
    try:
        conn.request("GET", "/api/v1/auth/context")
        response = conn.getresponse()
        if response.status != 200:
            raise SystemExit("Could not obtain CSRF context")
        csrf = json.loads(response.read())["csrf_token"]
        cookie: SimpleCookie = SimpleCookie()
        cookie.load(response.getheader("set-cookie", ""))
        headers = {
            "Authorization": f"Bearer {token}",
            "Origin": origin,
            "X-CSRF-Token": csrf,
            "Content-Type": "application/json",
            "Cookie": "; ".join(f"{k}={v.value}" for k, v in cookie.items()),
        }
        bulk = len(bundle.items) > 1
        params = "?file_format=json&content_type=mixed&policy=revise"
        path = (
            "/api/v1/admin/imports/preview" + params
            if bulk
            else "/api/v1/admin/content/import?dry_run=" + str(dry_run).lower()
        )
        conn.request("POST", path, body=body, headers=headers)
        response = conn.getresponse()
        result = json.loads(response.read())
        print(json.dumps(result, indent=2))
        if response.status != 200 or bulk and result.get("outcome") != "validated":
            raise SystemExit(1)
        if bulk and not dry_run:
            if input("Type IMPORT to create the displayed draft revisions: ") != "IMPORT":
                raise SystemExit("Cancelled")
            conn.request(
                "POST",
                "/api/v1/admin/imports/execute" + params + "&confirmation=" + result["id"],
                body=body,
                headers=headers,
            )
            response = conn.getresponse()
            result = json.loads(response.read())
            print(json.dumps(result, indent=2))
            if response.status != 200 or result.get("outcome") != "completed":
                raise SystemExit(1)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?")
    parser.add_argument("--origin", default="http://localhost:8000")
    mode = parser.add_mutually_exclusive_group()
    for name in ("schema", "dry-run", "apply"):
        mode.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    if args.schema:
        print(json.dumps(Bundle.model_json_schema(), indent=2))
        return
    if not args.path:
        parser.error("Supply an input file")
    try:
        raw, bundle = read_file(args.path)
    except ValidationError as exc:
        for error in exc.errors(include_input=False, include_url=False):
            print(error["loc"], error["msg"])
        raise SystemExit(1) from None
    except (ValueError, OSError, RecursionError) as exc:
        raise SystemExit(str(exc)) from None
    if args.apply or args.dry_run:
        send(bundle, args.origin, args.dry_run, raw)
    else:
        print(f"{len(bundle.items)} items passed local schema validation. No database access.")


if __name__ == "__main__":
    main()
