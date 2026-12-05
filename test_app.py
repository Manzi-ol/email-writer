import unittest

from app import app, generate_email, make_subject, normalize_bullets


class HelperTests(unittest.TestCase):
    def test_normalize_string_bullets(self):
        self.assertEqual(
            normalize_bullets("- One\n* Two\n3. Three\n\n"),
            ["One", "Two", "Three"],
        )

    def test_normalize_list_bullets(self):
        self.assertEqual(normalize_bullets(["One", " Two "]), ["One", "Two"])

    def test_subject_is_capitalized_and_trimmed(self):
        self.assertEqual(make_subject("request a demo."), "Request a demo")
        self.assertLessEqual(len(make_subject("x" * 120)), 78)


class DraftTests(unittest.TestCase):
    def test_formal_tone(self):
        draft = generate_email("Jane", "request a project update", "formal", ["Status", "Blockers"], "Manzi")
        self.assertEqual(draft["subject"], "Request a project update")
        self.assertIn("Dear Jane,", draft["body"])
        self.assertIn("I am writing to request a project update.", draft["body"])
        self.assertIn("- Status", draft["body"])
        self.assertIn("- Blockers", draft["body"])
        self.assertIn("Best regards,", draft["body"])
        self.assertTrue(draft["body"].rstrip().endswith("Manzi"))

    def test_friendly_tone(self):
        draft = generate_email("Jane", "share the notes", "friendly", ["Draft attached"], "Manzi")
        self.assertIn("Hi Jane,", draft["body"])
        self.assertIn("Hope you are doing well!", draft["body"])
        self.assertIn("Thanks so much,", draft["body"])

    def test_concise_tone_is_shorter(self):
        bullets = ["One", "Two"]
        formal = generate_email("Jane", "share the notes", "formal", bullets, "Manzi")
        concise = generate_email("Jane", "share the notes", "concise", bullets, "Manzi")
        self.assertLess(len(concise["body"]), len(formal["body"]))
        self.assertIn("- One", concise["body"])

    def test_bullets_are_optional(self):
        draft = generate_email("Jane", "say hello", "formal", [], "")
        self.assertNotIn("- ", draft["body"])

    def test_invalid_tone(self):
        with self.assertRaises(ValueError):
            generate_email("Jane", "say hello", "angry")


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_index(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Email Writer", response.data)

    def test_generate(self):
        response = self.client.post("/api/generate", json={
            "recipient": "Jane",
            "purpose": "request a project update",
            "tone": "formal",
            "bullets": "Status\nBlockers",
            "sender": "Manzi",
        })
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["source"], "offline")
        self.assertIn("Dear Jane,", data["body"])
        self.assertIn("- Blockers", data["body"])

    def test_bullets_as_list(self):
        response = self.client.post("/api/generate", json={
            "recipient": "Jane",
            "purpose": "share notes",
            "bullets": ["One", "Two"],
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("- Two", response.get_json()["body"])

    def test_missing_recipient(self):
        response = self.client.post("/api/generate", json={"purpose": "hello"})
        self.assertEqual(response.status_code, 400)

    def test_missing_purpose(self):
        response = self.client.post("/api/generate", json={"recipient": "Jane"})
        self.assertEqual(response.status_code, 400)

    def test_bad_tone(self):
        response = self.client.post("/api/generate", json={
            "recipient": "Jane", "purpose": "hello", "tone": "angry",
        })
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()