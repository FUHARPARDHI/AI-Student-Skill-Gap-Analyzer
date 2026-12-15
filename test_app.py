import io
import os
import tempfile
import unittest

from app import app
import analyzer
import database


class TestSmartResumeAnalyzer(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.orig_db_path = database.DB_PATH
        self.orig_upload_folder = app.config["UPLOAD_FOLDER"]

        database.DB_PATH = os.path.join(self.temp_dir.name, "test_resume_analyzer.db")
        app.config["UPLOAD_FOLDER"] = os.path.join(self.temp_dir.name, "uploads")
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        app.config["TESTING"] = True

        self.client = app.test_client()
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self.orig_db_path
        app.config["UPLOAD_FOLDER"] = self.orig_upload_folder
        self.temp_dir.cleanup()

    def test_database_operations_search_and_stats(self):
        id1 = database.save_analysis(
            filename="resume_a.pdf",
            job_title="Python Developer",
            score=85,
            matched_skills=["Python", "SQL", "Flask"],
            missing_skills=["Docker"],
            all_resume_skills=["Python", "SQL", "Flask", "Git"],
            suggestions=["Add Docker to resume"],
            resume_text_preview="Python Flask SQL developer",
            jd_preview="Looking for Python, SQL, Flask, Docker",
        )
        id2 = database.save_analysis(
            filename="resume_b.pdf",
            job_title="Data Analyst",
            score=50,
            matched_skills=["SQL"],
            missing_skills=["Tableau"],
            all_resume_skills=["SQL", "Pandas"],
            suggestions=["Add Tableau"],
        )
        self.assertIsNotNone(id1)
        self.assertIsNotNone(id2)

        record = database.get_analysis_by_id(id1)
        self.assertIsNotNone(record)
        self.assertEqual(record["score"], 85)
        self.assertIn("Git", record["all_resume_skills"])

        # Search and sort
        filtered = database.get_all_analyses(search_query="analyst")
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["job_title"], "Data Analyst")

        sorted_asc = database.get_all_analyses(sort_by="score_asc")
        self.assertEqual([r["score"] for r in sorted_asc], [50, 85])

        # Stats
        stats = database.get_stats()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["best_score"], 85)
        self.assertEqual(stats["avg_score"], 67.5)

        # Delete
        self.assertTrue(database.delete_analysis(id1))
        self.assertIsNone(database.get_analysis_by_id(id1))

    def test_analyzer_logic_and_regressions(self):
        # Basic match math: 5 matched out of 7 = 71%
        resume_text = "I am a Python developer skilled in Flask, SQL, HTML, CSS, and Git."
        jd_text = "Looking for a developer with Python, SQL, Flask, HTML, CSS, Docker, and AWS."
        result = analyzer.analyze_resume(resume_text, jd_text)

        self.assertEqual(result["score"], 71)
        self.assertIn("Python", result["matched_skills"])
        self.assertIn("Git", result["all_resume_skills"])
        self.assertIn("Docker", result["missing_skills"])
        self.assertIn("AWS", result["missing_skills"])

        # Regression 1: C++ / C# must not falsely extract C; Spring Boot must not extract Spring; Seaborn spelled right
        skills = analyzer.extract_skills("Experience with C++, C#, Spring Boot, and Seaborn.")
        self.assertEqual(skills, {"C++", "C#", "Spring Boot", "Seaborn"})

        # Regression 2: Percentage metric '35% ' must be detected (no trailing \b bug),
        # and 'skilled' must NOT satisfy the action verb check for 'led'
        tips = analyzer.generate_suggestions(
            "Skilled engineer. Achieved 35% faster queries. Projects Education Certifications.",
            matched_skills={"Python"},
            missing_skills=set(),
            score=90,
        )
        tips_joined = " ".join(tips)
        self.assertNotIn("Quantify your achievements", tips_joined)
        self.assertIn("Use strong action verbs", tips_joined)

        # Regression 3: Fallback scoring ignores stop words
        fallback = analyzer.analyze_resume(
            "Looking for experience with work and team skills.",
            "Looking for a SAP ABAP Consultant with strong communication.",
        )
        self.assertLess(fallback["score"], 50)

    def test_routes_get_and_reuse(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/upload").status_code, 200)
        self.assertEqual(self.client.get("/history").status_code, 200)

        # Non-existent ID redirects cleanly
        missing_resp = self.client.get("/result/99999", follow_redirects=True)
        self.assertEqual(missing_resp.status_code, 200)
        self.assertIn(b"Analysis report not found.", missing_resp.data)

    def test_analyze_sample_and_path_traversal_guard(self):
        resp = self.client.post(
            "/analyze",
            data={
                "use_sample": "sample_resume_python_dev.pdf",
                "job_title": "Python Developer",
                "job_description": "We require Python, Flask, SQL, HTML, CSS, Docker, and AWS.",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Resume Match Summary", resp.data)
        self.assertIn(b"Docker", resp.data)
        self.assertIn(b"Other Skills Detected in Your Resume", resp.data)

        # Traversal attempt rejected
        bad_resp = self.client.post(
            "/analyze",
            data={
                "use_sample": "../app.py",
                "job_description": "Python Flask",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Selected sample resume is invalid.", bad_resp.data)

    def test_upload_pdf_saves_nonzero_file_and_cleans_up_on_delete(self):
        sample_path = os.path.join(os.path.dirname(__file__), "sample_data", "sample_resume_python_dev.pdf")
        with open(sample_path, "rb") as f:
            pdf_bytes = f.read()

        resp = self.client.post(
            "/analyze",
            data={
                "resume_file": (io.BytesIO(pdf_bytes), "my_resume.pdf"),
                "job_title": "Backend Engineer",
                "job_description": "Requires Python, Flask, PostgreSQL, Docker, Git",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Backend Engineer", resp.data)

        # Saved file exists and is non-empty (verifies seek(0) works)
        saved_files = os.listdir(app.config["UPLOAD_FOLDER"])
        self.assertEqual(len(saved_files), 1)
        saved_file_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_files[0])
        self.assertGreater(os.path.getsize(saved_file_path), 0)

        # Delete entry removes both DB record and uploaded PDF
        all_rows = database.get_all_analyses()
        self.assertEqual(len(all_rows), 1)
        del_resp = self.client.post(f"/delete/{all_rows[0]['id']}", follow_redirects=True)
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(len(os.listdir(app.config["UPLOAD_FOLDER"])), 0)

    def test_rest_api_and_csv_export(self):
        # Empty JD returns 400 JSON
        err = self.client.post("/api/analyze", data={"job_description": ""})
        self.assertEqual(err.status_code, 400)
        self.assertIn("error", err.get_json())

        # Valid sample analysis via API
        created = self.client.post(
            "/api/analyze",
            data={
                "use_sample": "sample_resume_data_analyst.pdf",
                "job_title": "Data Analyst",
                "job_description": "Python, SQL, Pandas, NumPy, Tableau, Docker",
            },
        )
        self.assertEqual(created.status_code, 201)
        payload = created.get_json()
        self.assertEqual(payload["job_title"], "Data Analyst")
        self.assertIn("Python", payload["matched_skills"])
        self.assertIn("Docker", payload["missing_skills"])

        # GET /api/history and /api/result/<id>
        hist = self.client.get("/api/history")
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(hist.get_json()["count"], 1)

        single = self.client.get(f"/api/result/{payload['id']}")
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.get_json()["id"], payload["id"])

        missing_api = self.client.get("/api/result/99999")
        self.assertEqual(missing_api.status_code, 404)

        # Reuse prefill check
        reuse_resp = self.client.get(f"/upload?reuse_id={payload['id']}")
        self.assertEqual(reuse_resp.status_code, 200)
        self.assertIn(b"Data Analyst", reuse_resp.data)

        # CSV export check
        csv_resp = self.client.get("/export-csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertEqual(csv_resp.mimetype, "text/csv")
        self.assertIn(b"ID,Filename,Job Title,Score (%)", csv_resp.data)
        self.assertIn(b"sample_resume_data_analyst.pdf", csv_resp.data)


if __name__ == "__main__":
    unittest.main()
