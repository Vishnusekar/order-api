import json
import socket
import subprocess
import sys
import time
import unittest
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OrdersContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            cls.port = listener.getsockname()[1]

        cls.process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(cls.port),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        cls.url = f"http://127.0.0.1:{cls.port}/orders"

        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if cls.process.poll() is not None:
                raise RuntimeError("Uvicorn exited before order contract test startup")
            try:
                request = Request(
                    cls.url,
                    data=json.dumps({"product": "  Widget  ", "quantity": 2}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(request, timeout=0.25) as response:
                    if response.status == 201:
                        return
            except (HTTPError, URLError):
                time.sleep(0.05)
        raise RuntimeError("Timed out waiting for Uvicorn order endpoint")

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        cls.process.wait(timeout=10)

    def test_valid_order_contract(self):
        request = Request(
            self.url,
            data=json.dumps({"product": "  Widget  ", "quantity": 2}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            payload = json.load(response)
            self.assertEqual(response.status, 201)

        self.assertEqual(set(payload), {"order_id", "product", "quantity", "status"})
        uuid.UUID(payload["order_id"])
        self.assertEqual(payload["product"], "Widget")
        self.assertEqual(payload["quantity"], 2)
        self.assertEqual(payload["status"], "created")


if __name__ == "__main__":
    unittest.main()
