import json
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def emit(event, **details):
    print(json.dumps({"event": event, "timestamp": timestamp(), **details}), flush=True)


def held_request(url, request_id):
    emit("request_started", request_id=request_id, url=url)
    request = Request(
        url,
        data=b'{"product":"Drain test","quantity":1}',
        headers={
            "Content-Type": "application/json",
            "X-Drain-Test-Id": request_id,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=40) as response:
            body = response.read().decode("utf-8")
            emit(
                "request_completed",
                request_id=request_id,
                status=response.status,
                body=body,
            )
            if response.status != 201:
                return 1
            try:
                payload = json.loads(body)
            except json.JSONDecodeError as error:
                emit("request_invalid_json", request_id=request_id, error=str(error))
                return 1
            expected_fields = {"order_id", "product", "quantity", "status"}
            if not isinstance(payload, dict) or set(payload) != expected_fields:
                emit("request_invalid_contract", request_id=request_id)
                return 1
            try:
                UUID(payload["order_id"])
            except (AttributeError, TypeError, ValueError):
                emit("request_invalid_order_id", request_id=request_id)
                return 1
            if (
                payload["product"] != "Drain test"
                or payload["quantity"] != 1
                or payload["status"] != "created"
            ):
                emit("request_invalid_contract", request_id=request_id)
                return 1
            return 0
    except HTTPError as error:
        emit(
            "request_http_error",
            request_id=request_id,
            status=error.code,
            body=error.read().decode("utf-8", "replace"),
        )
    except (TimeoutError, URLError, OSError) as error:
        emit(
            "request_client_failure",
            request_id=request_id,
            error_type=type(error).__name__,
            error=str(error),
        )
    return 1


def service_routes(url, terminating_pod, count):
    for index in range(count):
        request = Request(
            url,
            data=b'{"product":"Route check","quantity":1}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=5) as response:
                pod = response.headers.get("X-Drain-Test-Pod", "missing")
                body = response.read().decode("utf-8")
                emit(
                    "service_route",
                    index=index + 1,
                    status=response.status,
                    pod=pod,
                    body=body,
                )
                if response.status != 201 or pod in (terminating_pod, "missing"):
                    return 1
        except (HTTPError, TimeoutError, URLError, OSError) as error:
            emit(
                "service_route_failure",
                index=index + 1,
                error_type=type(error).__name__,
                error=str(error),
            )
            return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "request":
        raise SystemExit(held_request(sys.argv[2], sys.argv[3]))
    if len(sys.argv) == 5 and sys.argv[1] == "service":
        raise SystemExit(service_routes(sys.argv[2], sys.argv[3], int(sys.argv[4])))
    raise SystemExit("usage: drain_test_client.py request URL REQUEST_ID | service URL POD COUNT")
