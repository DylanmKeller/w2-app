import os
import unittest

# app.py refuses to start without DATABASE_URL, so set it before importing.
os.environ.setdefault("DATABASE_URL", "postgresql:///w2_app")

from app import app


class RuleTests(unittest.TestCase):
    """Rules from NOTES.md that must hold in every version of the app."""

    def setUp(self):
        self.client = app.test_client()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)

    def test_patch_cannot_change_location(self):
        response = self.client.patch("/items/1", json={"location": "North Yard"})
        self.assertEqual(response.status_code, 400)

    def test_cannot_delete_item_with_history(self):
        response = self.client.delete("/items/1")
        self.assertEqual(response.status_code, 409)

    def test_cannot_change_quantity_and_verify_together(self):
        before = self.client.get("/items/3").get_json()["quantity"]
        response = self.client.patch("/items/3", json={"quantity": before + 5, "status": "verified"})
        self.assertEqual(response.status_code, 400)
        after = self.client.get("/items/3").get_json()["quantity"]
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
