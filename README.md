# HireLens — AI Resume Screening System

HireLens is a full-stack internship mini-project that screens a batch of resumes against a job description. The backend extracts resume text and uses lightweight NLP to compare skills, education, experience, and job-language similarity. It returns transparent scores and a ranked shortlist for recruiter review.

## Project structure

```text
HireLens/
├── backend/
│   ├── app.py              # Flask API and local web server
│   ├── analyzer.py         # Resume parsing, NLP matching, and ranking
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── index.html          # Screening interface
│   ├── styles.css          # Responsive layout and visual styling
│   └── app.js              # Uploads, API calls, results, and CSV export
├── .gitignore
├── gitattributes
└── README.md
```

## Run HireLens

Install Python 3.10 or later. Open a terminal in the `HireLens` folder and run:

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
python backend\app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
python backend/app.py
```

Then open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Keep the terminal window running while using the app. Stop the local server with Ctrl+C.

## Screening workflow

1. Paste the job description, including skills, education, and experience requirements.
2. Upload up to 30 PDF, DOCX, TXT, or MD resumes (maximum 10 MB each).
3. Select **Analyze and rank**. HireLens extracts resume details, compares them with the role, calculates a score, and sorts candidates by relevance.
4. Review matched and missing skills, education, experience evidence, score breakdowns, and export the ranked shortlist to CSV.

## NLP and matching approach

- **Skills:** a curated skills vocabulary maps common variants to normalized skill labels. The app shows role skills found in a resume and those not detected.
- **Education and experience:** common degree names are detected, job-description ranges such as “0–2 years” are preserved, and candidate experience is estimated from explicit duration phrases or month/year ranges in the work-experience section. The experience section is summarized when a recognizable heading is present.
- **Job-language similarity:** a TF-IDF weighted cosine similarity compares job description and resume text.
- **Match score:** skill coverage 55%, experience 20%, education 15%, and TF-IDF similarity 10%. If the role omits education or experience requirements, that component uses a neutral 70% baseline.

The two standout features are an explainable score with qualification evidence and automatic ranking of multiple candidates.

## Limitations

This is a small NLP prototype, not a trained hiring model. Skill detection uses an editable vocabulary; education and experience detection use patterns. Text extraction supports ordinary PDFs, DOCX, TXT, and MD. Scanned image PDFs need OCR and are not supported. Extraction may miss unusual wording or misread context. The system does not assess skill depth or candidate potential, and should only support consistent human review—not make hiring decisions. Uploaded resumes are processed locally by the Flask server and are not stored by the application.
