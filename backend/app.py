import io
import json
import math
import os
import re
import sqlite3
import zipfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree

from flask import Flask, jsonify, request, send_from_directory
from pypdf import PdfReader
from pypdf.errors import PdfReadError


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
STOP_WORDS = set(
    "a about above after again against all am an and any are as at be because been "
    "before being below between both but by can did do does doing down during each "
    "few for from further had has have having he her here hers herself him himself "
    "his how i if in into is it its itself just me more most my myself no nor not "
    "of off on once only or other our ours ourselves out over own same she should "
    "so some such than that the their theirs them themselves then there these they "
    "this those through to too under until up very was we were what when where which "
    "while who whom why will with you your yours yourself yourselves".split()
)

SKILL_CATALOG = [
    "python", "java", "javascript", "typescript", "react", "node.js", "flask",
    "django", "fastapi", "sql", "postgresql", "mysql", "sqlite", "mongodb",
    "scikit-learn", "machine learning", "deep learning", "pandas", "numpy",
    "data analysis", "data visualization", "power bi", "tableau", "excel",
    "natural language processing", "tensorflow", "pytorch", "aws", "azure",
    "docker", "kubernetes", "git", "rest api", "html", "css", "linux",
    "communication", "project management", "agile", "statistics",
]

JOBS = [
    {
        "id": "j-001", "title": "Python Backend Developer", "company": "Northstar Labs",
        "location": "Remote", "type": "Full-time", "level": "Mid-level",
        "skills": ["python", "flask", "sql", "rest api", "git", "docker"],
        "description": "Build reliable web services and REST APIs with Python. Design SQL data models, write maintainable tests, and collaborate through Git-based workflows.",
    },
    {
        "id": "j-002", "title": "Frontend React Engineer", "company": "Canvas & Co.",
        "location": "New York, NY", "type": "Full-time", "level": "Mid-level",
        "skills": ["javascript", "typescript", "react", "html", "css", "rest api", "git"],
        "description": "Create accessible, responsive product experiences with React and modern JavaScript. Integrate REST APIs and partner with design and product teams.",
    },
    {
        "id": "j-003", "title": "Machine Learning Engineer", "company": "Vector AI",
        "location": "Remote", "type": "Full-time", "level": "Senior",
        "skills": ["python", "scikit-learn", "machine learning", "pandas", "numpy", "sql", "docker"],
        "description": "Develop and deploy machine learning models using Python, scikit-learn, pandas, and NumPy. Evaluate model quality and productionize data pipelines.",
    },
    {
        "id": "j-004", "title": "Data Analyst", "company": "Brightline Health",
        "location": "Chicago, IL", "type": "Full-time", "level": "Entry-level",
        "skills": ["sql", "python", "excel", "tableau", "data analysis", "statistics"],
        "description": "Turn business questions into actionable insights using SQL, Python, spreadsheets, and dashboards. Communicate findings with clear data visualizations.",
    },
    {
        "id": "j-005", "title": "Full Stack Developer", "company": "Orbit Commerce",
        "location": "Austin, TX", "type": "Full-time", "level": "Mid-level",
        "skills": ["javascript", "react", "node.js", "sql", "rest api", "docker", "git"],
        "description": "Deliver end-to-end web features with React, Node.js, SQL, and REST APIs. Own work from implementation through deployment in an agile team.",
    },
    {
        "id": "j-006", "title": "Data Scientist", "company": "Fieldnote Analytics",
        "location": "Remote", "type": "Full-time", "level": "Mid-level",
        "skills": ["python", "machine learning", "statistics", "pandas", "numpy", "data visualization", "sql"],
        "description": "Explore datasets, build predictive models, and explain results to stakeholders. Use Python, statistics, SQL, and visualization tools to guide decisions.",
    },
    {
        "id": "j-007", "title": "Cloud Platform Engineer", "company": "Nimbus Systems",
        "location": "Seattle, WA", "type": "Full-time", "level": "Senior",
        "skills": ["aws", "docker", "kubernetes", "linux", "python", "git", "postgresql"],
        "description": "Operate scalable cloud infrastructure on AWS. Build containerized services with Docker and Kubernetes, automate with Python, and support Linux systems.",
    },
    {
        "id": "j-008", "title": "NLP Research Associate", "company": "Language Foundry",
        "location": "Boston, MA", "type": "Contract", "level": "Entry-level",
        "skills": ["python", "natural language processing", "machine learning", "pytorch", "pandas", "statistics"],
        "description": "Prototype and evaluate natural language processing systems. Apply Python and machine learning methods to text datasets and share reproducible results.",
    },
    {
        "id": "j-009", "title": "Business Intelligence Analyst", "company": "Meridian Group",
        "location": "Denver, CO", "type": "Full-time", "level": "Mid-level",
        "skills": ["sql", "power bi", "tableau", "excel", "data visualization", "communication"],
        "description": "Build dashboards and reporting workflows with SQL, Power BI, and Tableau. Translate stakeholder needs into clear metrics and actionable visualizations.",
    },
    {
        "id": "j-010", "title": "Technical Project Coordinator", "company": "Common Ground",
        "location": "Remote", "type": "Full-time", "level": "Mid-level",
        "skills": ["project management", "agile", "communication", "sql", "javascript", "git"],
        "description": "Coordinate cross-functional software delivery in an agile environment. Track project milestones and communicate effectively with technical teams.",
    },
]


@contextmanager
def connect_db(database_path):
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize_db(database_path):
    Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    with connect_db(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                skills TEXT NOT NULL,
                resume_text TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS match_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                results_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def extract_resume_text(upload):
    filename = (upload.filename or "").lower()
    content = upload.read()
    if not content:
        raise ValueError("The uploaded resume is empty.")
    if filename.endswith(".txt"):
        return content.decode("utf-8-sig", errors="replace")
    if filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if filename.endswith(".docx"):
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            document = ElementTree.fromstring(archive.read("word/document.xml"))
        return " ".join(
            node.text or ""
            for node in document.iter()
            if node.tag.endswith("}t")
        )
    raise ValueError("Upload a PDF, DOCX, or TXT resume.")


def extract_skills(text):
    found = []
    for skill in SKILL_CATALOG:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(skill)
    return found


def rank_jobs(profile_text, skills):
    documents = [
        " ".join([job["title"], job["description"], *job["skills"]])
        for job in JOBS
    ]
    tokenized_documents = []
    for text in [profile_text, *documents]:
        words = [
            word for word in re.findall(r"(?u)\b\w\w+\b", text.lower())
            if word not in STOP_WORDS
        ]
        tokenized_documents.append(Counter(
            words[index] if size == 1 else f"{words[index]} {words[index + 1]}"
            for size in (1, 2)
            for index in range(len(words) - size + 1)
        ))

    document_frequency = Counter()
    for document in tokenized_documents:
        document_frequency.update(document.keys())
    document_count = len(tokenized_documents)

    tfidf_vectors = []
    for document in tokenized_documents:
        vector = {
            term: frequency * (math.log((document_count + 1) / (frequency_in_documents + 1)) + 1)
            for term, frequency in document.items()
            for frequency_in_documents in (document_frequency[term],)
        }
        norm = math.sqrt(sum(weight * weight for weight in vector.values()))
        tfidf_vectors.append({
            term: weight / norm for term, weight in vector.items()
        } if norm else {})

    profile_vector = tfidf_vectors[0]
    semantic_scores = [
        sum(weight * document.get(term, 0) for term, weight in profile_vector.items())
        for document in tfidf_vectors[1:]
    ]
    profile_skills = set(skills)

    results = []
    for index, job in enumerate(JOBS):
        matched = [skill for skill in job["skills"] if skill in profile_skills]
        missing = [skill for skill in job["skills"] if skill not in profile_skills]
        coverage = len(matched) / len(job["skills"])
        score = round((coverage * 0.8 + semantic_scores[index] * 0.2) * 100)
        results.append({
            **job,
            "score": min(score, 100),
            "matched_skills": matched,
            "missing_skills": missing,
        })
    return sorted(results, key=lambda result: (-result["score"], result["title"]))


def create_app(database_path=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
    app.config["DATABASE_PATH"] = database_path or os.environ.get(
        "DATABASE_PATH", str(Path(__file__).with_name("matcher.db"))
    )
    app.config["PUBLIC_DEMO"] = os.environ.get("PUBLIC_DEMO", "").lower() in {
        "1", "true", "yes",
    }
    initialize_db(app.config["DATABASE_PATH"])
    app.config["FRONTEND_DIR"] = str(FRONTEND_DIR)

    @app.after_request
    def add_cors_headers(response):
        allowed_origins = {
            origin.strip()
            for origin in os.environ.get(
                "FRONTEND_ORIGIN",
                "http://localhost:5173,http://127.0.0.1:5173,"
                "https://jayshree2929.github.io",
            ).split(",")
            if origin.strip()
        }
        request_origin = request.headers.get("Origin")
        if request_origin in allowed_origins:
            response.headers["Access-Control-Allow-Origin"] = request_origin
            response.headers.add("Vary", "Origin")
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        return response

    @app.get("/")
    def frontend_preview():
        return send_from_directory(app.config["FRONTEND_DIR"], "preview.html")

    @app.get("/src/styles.css")
    def frontend_styles():
        return send_from_directory(
            str(Path(app.config["FRONTEND_DIR"]) / "src"), "styles.css"
        )

    @app.get("/manifest.json")
    def frontend_manifest():
        return send_from_directory(
            str(Path(app.config["FRONTEND_DIR"]) / "public"), "manifest.json"
        )

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/jobs")
    def get_jobs():
        return jsonify({"jobs": JOBS})

    @app.post("/api/match")
    def match_profile():
        manual_skills = request.form.get("skills", "").strip()
        resume_text = ""
        resume = request.files.get("resume")
        if resume and resume.filename:
            try:
                resume_text = extract_resume_text(resume)
            except (
                ValueError, zipfile.BadZipFile, KeyError, PdfReadError,
                ElementTree.ParseError,
            ) as error:
                return jsonify({"error": str(error) or "The resume could not be read."}), 400

        profile_text = " ".join(part for part in (manual_skills, resume_text) if part).strip()
        if not profile_text:
            return jsonify({"error": "Enter your skills or upload a resume to get started."}), 400

        skills = extract_skills(profile_text)
        results = rank_jobs(profile_text, skills)
        if app.config["PUBLIC_DEMO"]:
            return jsonify({
                "skills": skills,
                "matches": results[:6],
            }), 201

        name = request.form.get("name", "").strip()[:120]
        email = request.form.get("email", "").strip()[:254]
        with connect_db(app.config["DATABASE_PATH"]) as connection:
            cursor = connection.execute(
                "INSERT INTO profiles (name, email, skills, resume_text) VALUES (?, ?, ?, ?)",
                (name, email, json.dumps(skills), resume_text[:20000]),
            )
            profile_id = cursor.lastrowid
            connection.execute(
                "INSERT INTO match_results (profile_id, results_json) VALUES (?, ?)",
                (profile_id, json.dumps(results)),
            )
        return jsonify({
            "profile_id": profile_id,
            "skills": skills,
            "matches": results[:6],
        }), 201

    @app.get("/api/profiles/<int:profile_id>/matches")
    def profile_matches(profile_id):
        if app.config["PUBLIC_DEMO"]:
            return jsonify({"error": "Profile not found."}), 404

        with connect_db(app.config["DATABASE_PATH"]) as connection:
            row = connection.execute(
                """
                SELECT p.id, p.name, p.skills, p.created_at, m.results_json
                FROM profiles p JOIN match_results m ON m.profile_id = p.id
                WHERE p.id = ? ORDER BY m.id DESC LIMIT 1
                """,
                (profile_id,),
            ).fetchone()
        if row is None:
            return jsonify({"error": "Profile not found."}), 404
        return jsonify({
            "profile_id": row["id"],
            "name": row["name"],
            "skills": json.loads(row["skills"]),
            "created_at": row["created_at"],
            "matches": json.loads(row["results_json"]),
        })

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify({"error": "Resume files must be 5 MB or smaller."}), 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        debug=os.environ.get("FLASK_DEBUG") == "1",
        port=5000,
    )
