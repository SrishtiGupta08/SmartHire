# SmartHire: AI-Based Resume Analyzer & Job Matcher

## Run on Windows (VS Code terminal, inside the SmartHire folder)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    cd backend
    uvicorn main:app --reload
Open http://127.0.0.1:8000 (do not double-click index.html).
If PowerShell blocks activation, use Command Prompt.

The database (backend/smarthire.db) and sample jobs are created on first run.
To use .env: copy `.env.example backend\.env`, then add `--env-file .env` to the uvicorn command.
An internet connection is needed for fonts, icons and charts.

## How it works (for interviews)
1. Frontend: one page; `script.js` switches screens using the URL hash and calls `/api/...` with `fetch`.
2. Login: passwords are salted and hashed (PBKDF2). Login returns a random token sent in the `Authorization` header.
3. Upload: `resume_parser.py` reads the PDF with PyMuPDF, then uses regex for contacts and headings.
4. Score (rules, not ML): email 5, phone 5, five sections 10 each, skills 3 each up to 30, length 10.
5. Job matcher: TF-IDF weighs words, cosine similarity compares the two weight vectors.
   The fit uses only those two texts, so percentages are often modest.
6. Recommendations: percentage of a job's required skills found in your resume.
7. Database: Users -> Resumes -> ResumeAnalysis and JobMatches; Jobs holds sample (fictional) listings.

## Limitations
Keyword-based skill list, no OCR, one login session per user, demo-level security.
