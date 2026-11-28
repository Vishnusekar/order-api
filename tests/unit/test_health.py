import asyncio
import unittest

from app.main import app, create_order, health, lifespan, OrderRequest


class HealthUnitTest(unittest.TestCase):
    def test_health_returns_canonical_response(self):
        self.assertEqual(health(), {"status": "healthy"})

    def test_operational_logs_exclude_submitted_values(self):
        order = OrderRequest.model_validate(
            {"product": "  secret-product  ", "quantity": 987}
        )

        with self.assertLogs("order-api", level="INFO") as captured:
            health()
            create_order(order)

            async def exercise_lifecycle():
                async with lifespan(app):
                    pass

            asyncio.run(exercise_lifecycle())

        log_output = "\n".join(captured.output)
        self.assertIn("health check passed", log_output)
        self.assertIn("order creation succeeded", log_output)
        self.assertIn("application starting", log_output)
        self.assertIn("application shutdown initiated", log_output)
        self.assertNotIn("secret-product", log_output)
        self.assertNotIn("987", log_output)


if __name__ == "__main__":
    unittest.main()
