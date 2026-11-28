import json
import socket
import subprocess
import sys
import time
import unittest
import uuid
from urllib.request import Request, urlopen


class OrdersIntegrationTest(unittest.TestCase):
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
                raise RuntimeError("Uvicorn exited before order integration test startup")
            try:
                with urlopen(f"http://127.0.0.1:{cls.port}/health", timeout=0.25):
                    return
            except Exception:
                time.sleep(0.05)
        raise RuntimeError("Timed out waiting for Uvicorn order endpoint")

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        cls.process.wait(timeout=10)

    def create_order(self, product, quantity):
        request = Request(
            self.url,
            data=json.dumps({"product": product, "quantity": quantity}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            return response.status, json.load(response)

    def test_normalized_product_and_distinct_ids(self):
        status_one, first = self.create_order("  Gadget  ", 3)
        status_two, second = self.create_order("Gadget", 3)

        self.assertEqual(status_one, 201)
        self.assertEqual(status_two, 201)
        self.assertEqual(first["product"], "Gadget")
        self.assertEqual(second["product"], "Gadget")
        uuid.UUID(first["order_id"])
        uuid.UUID(second["order_id"])
        self.assertNotEqual(first["order_id"], second["order_id"])


if __name__ == "__main__":
    unittest.main()
