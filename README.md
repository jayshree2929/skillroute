# Skillroute — AI-Powered Job and Skill Matcher

Skillroute is a full-stack job-matching MVP. Enter skills or upload a PDF, DOCX, or TXT resume to see roles ranked by skill coverage and TF-IDF text similarity. Results show matched and missing skills, and each matching profile and result set is saved in SQLite.

## Stack

- **Frontend:** React, Vite, Lucide icons, responsive CSS
- **API:** Python, Flask
- **Matching:** TF-IDF vectors and cosine similarity, combined with explicit skill coverage
- **Storage:** SQLite

## Run locally

### 1. Start the API

From the project root, create and activate a virtual environment, then install dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python backend\app.py
```

The website and API are available at `http://localhost:5000`. Its SQLite database is created at `backend\matcher.db`.

### 2. (Optional) Start the React development app

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). The Flask API allows both localhost and 127.0.0.1 Vite origins by default. To set a different allowed frontend origin, set `FRONTEND_ORIGIN` before starting the API; multiple origins can be comma-separated.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | API health check |
| `GET` | `/api/jobs` | Browse the seeded job catalog |
| `POST` | `/api/match` | Submit `name`, `skills`, and/or a `resume` file as multipart form data |
| `GET` | `/api/profiles/<id>/matches` | Retrieve a saved profile and its latest match results |

Resume uploads are limited to 5 MB. Supported formats are PDF, DOCX, and plain text.

## Deploy a public demo on Render

1. Push this project to a GitHub repository. The root `.gitignore` excludes local environments, dependencies, and SQLite files.
2. In Render, choose **New → Blueprint**, connect the repository, and deploy its root `render.yaml`.
3. Use the `onrender.com` URL Render shows for the service as the resume demo link.

The free demo runs in privacy mode: it generates matches without storing profiles or uploaded resume text. Its local SQLite file is ephemeral and exists only to initialize the app. Free services can spin down while idle, so the first visit after inactivity may take a little longer.

## Run tests

```powershell
python -m unittest discover -s backend -v
```

The tests cover matching, resume text extraction, profile persistence, public-demo privacy behavior, input validation, and health/profile lookup endpoints.
