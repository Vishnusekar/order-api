import unittest

from pydantic import ValidationError

from app.main import OrderRequest


class OrderValidationUnitTest(unittest.TestCase):
    def assert_rejected(self, payload):
        with self.assertRaises(ValidationError):
            OrderRequest.model_validate(payload)

    def test_missing_fields_are_rejected(self):
        self.assert_rejected({})
        self.assert_rejected({"product": "Widget"})
        self.assert_rejected({"quantity": 1})

    def test_invalid_product_values_are_rejected(self):
        for product in (None, "", "   ", 123, 1.5, True, [], {}):
            with self.subTest(product=product):
                self.assert_rejected({"product": product, "quantity": 1})

    def test_invalid_quantity_values_are_rejected(self):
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
                self.assert_rejected({"product": "Widget", "quantity": quantity})

    def test_unexpected_fields_are_rejected(self):
        self.assert_rejected(
            {"product": "Widget", "quantity": 1, "customer": "secret"}
        )

    def test_valid_product_is_normalized(self):
        order = OrderRequest.model_validate(
            {"product": "  Widget  ", "quantity": 2}
        )
        self.assertEqual(order.product, "Widget")
        self.assertEqual(order.quantity, 2)


if __name__ == "__main__":
    unittest.main()
