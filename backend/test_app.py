import io
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app import create_app


class MatcherApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app(str(Path(self.temp_dir.name) / "test.sqlite3"))
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_match_returns_ranked_results_and_persists_profile(self):
        response = self.client.post(
            "/api/match",
            data={
                "name": "Taylor",
                "skills": "Python Flask SQL REST API Git Docker",
            },
        )
        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertEqual(payload["matches"][0]["title"], "Python Backend Developer")
        self.assertIn("python", payload["skills"])
        stored = self.client.get(
            "/api/profiles/{}/matches".format(payload["profile_id"])
        )
        self.assertEqual(stored.status_code, 200)
        self.assertEqual(stored.get_json()["name"], "Taylor")

    def test_resume_text_is_parsed_and_combined_with_manual_skills(self):
        response = self.client.post(
            "/api/match",
            data={
                "skills": "React",
                "resume": (io.BytesIO(b"Python, SQL, and data analysis"), "resume.txt"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue({"react", "python", "sql", "data analysis"}.issubset(
            set(response.get_json()["skills"])
        ))

    def test_empty_input_and_unsupported_resume_are_rejected(self):
        empty = self.client.post("/api/match", data={})
        self.assertEqual(empty.status_code, 400)
        unsupported = self.client.post(
            "/api/match",
            data={"resume": (io.BytesIO(b"resume"), "resume.rtf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(unsupported.status_code, 400)

    def test_health_and_unknown_profile(self):
        self.assertEqual(self.client.get("/api/health").get_json()["status"], "ok")
        self.assertEqual(self.client.get("/api/profiles/999/matches").status_code, 404)

    def test_preview_page_and_stylesheet_are_served(self):
        with self.client.get("/") as page:
            self.assertEqual(page.status_code, 200)
            self.assertIn(b'id="match-form"', page.data)
        with self.client.get("/src/styles.css") as stylesheet:
            self.assertEqual(stylesheet.status_code, 200)
            self.assertIn(b".submit-button", stylesheet.data)
        with self.client.get("/manifest.json") as manifest:
            self.assertEqual(manifest.status_code, 200)
            self.assertIn(b'"display": "standalone"', manifest.data)

    def test_cors_allows_vite_and_github_pages_origins(self):
        for origin in (
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "https://jayshree2929.github.io",
        ):
            with self.subTest(origin=origin):
                response = self.client.get("/api/health", headers={"Origin": origin})
                self.assertEqual(
                    response.headers["Access-Control-Allow-Origin"], origin
                )

    def test_public_demo_returns_matches_without_storing_profile_data(self):
        self.app.config["PUBLIC_DEMO"] = True
        response = self.client.post(
            "/api/match",
            data={
                "name": "Taylor",
                "skills": "Python Flask SQL",
                "resume": (io.BytesIO(b"Python developer"), "resume.txt"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertNotIn("profile_id", payload)
        self.assertGreater(len(payload["matches"]), 0)
        with closing(sqlite3.connect(self.app.config["DATABASE_PATH"])) as connection:
            profile_count = connection.execute(
                "SELECT COUNT(*) FROM profiles"
            ).fetchone()[0]
        self.assertEqual(profile_count, 0)
        self.assertEqual(
            self.client.get("/api/profiles/1/matches").status_code, 404
        )


if __name__ == "__main__":
    unittest.main()
