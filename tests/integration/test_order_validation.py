import json
import socket
import subprocess
import sys
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OrderValidationIntegrationTest(unittest.TestCase):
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
                raise RuntimeError("Uvicorn exited before validation test startup")
            try:
                with urlopen(
                    f"http://127.0.0.1:{cls.port}/health",
                    timeout=0.25,
                ):
                    return
            except (HTTPError, URLError):
                time.sleep(0.05)
        raise RuntimeError("Timed out waiting for Uvicorn validation endpoint")

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        cls.process.wait(timeout=10)

    def assert_http_422(self, payload):
        request = Request(
            self.url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=2) as response:
                self.fail(f"expected HTTP 422, received HTTP {response.status}")
        except HTTPError as error:
            self.assertEqual(error.code, 422)
            response_payload = json.load(error)
            self.assertIsInstance(response_payload, dict)
            self.assertIn("detail", response_payload)
            self.assertIsInstance(response_payload["detail"], list)
            self.assertTrue(response_payload["detail"])
            for validation_error in response_payload["detail"]:
                self.assertIsInstance(validation_error, dict)
                self.assertIn("type", validation_error)
                self.assertIn("loc", validation_error)
                self.assertIn("msg", validation_error)
            serialized = json.dumps(response_payload)
            self.assertNotIn("secret", serialized.lower())

    def test_missing_fields(self):
        for payload in ({}, {"product": "Widget"}, {"quantity": 1}):
            with self.subTest(payload=payload):
                self.assert_http_422(payload)

    def test_invalid_product_values(self):
        for product in (None, "", "   ", 123, 1.5, True, [], {}):
            with self.subTest(product=product):
                self.assert_http_422({"product": product, "quantity": 1})

    def test_invalid_quantity_values(self):
        for quantity in (
            None,
            True,
            False,
            "1",
            "1.0",
            1.0,
            1.5,
            0,
            -1,
            [],
            {},
        ):
            with self.subTest(quantity=quantity):
                self.assert_http_422({"product": "Widget", "quantity": quantity})

    def test_unexpected_fields(self):
        self.assert_http_422(
            {"product": "Widget", "quantity": 1, "customer": "secret"}
        )


if __name__ == "__main__":
    unittest.main()
