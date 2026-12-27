# D\*CODE --- Project Memory and Status

**Last updated:** 27 December 2026\
**Project root:** `D:\D_code`

## 1. Project identity

D\*CODE is a Python Code Intelligence platform. Its goal is to turn
Python source code into structured static-analysis insights,
beginner-friendly explanations, Control Flow Graph visualisations, and
downloadable PDF reports.

## 2. Current status

**Core analysis workflow: working in the current local development
build.**

The user has tested different kinds of Python code and confirmed that: -
Code analysis works. - The report is displayed and explained correctly
in the tested examples. - CFG images display correctly. - PDF viewing
works. - PDF downloading works.

History and My Reports are currently interface placeholders. Persistent
storage has not yet been implemented. The user has decided to postpone
this work until a later development session.

## 3. Completed components

-   React + Vite frontend.
-   FastAPI backend.
-   Integrated static analysis engine coordinating 14 analysis areas.
-   Structured report with 13 sections.
-   Groq-assisted explanation layer, with analyzers intended to remain
    the source of technical facts.
-   Graphviz-based CFG generation.
-   CFG display in the frontend report.
-   ReportLab-based PDF generation.
-   Frontend PDF View and Download actions.
-   Landing page and workspace navigation.
-   Different Python code patterns tested by the user.

## 4. Deferred work

### History

-   Automatically record successful analyses.
-   Persist code, timestamp, and useful summary fields.
-   Allow users to reopen and delete entries.

### My Reports

-   Allow users to save selected analyses.
-   Support custom report names.
-   Persist the complete report, including CFG image data where
    required.
-   Allow users to reopen and delete saved reports.

### Proposed database

SQLite is the recommended starting point for the next implementation
phase because the current backend is Python/FastAPI and the initial
product is being developed locally. This is a proposal, not an
implemented component. Reassess the database choice if deployment or
multi-user requirements change.

## 5. Current technology stack

-   Frontend: React, Vite, JavaScript/JSX, CSS.
-   Backend: Python, FastAPI.
-   Analysis: integrated static analysis components.
-   Explanation: Groq API.
-   Graphs: Graphviz.
-   PDF: ReportLab.
-   Tests: pytest.
-   Proposed future persistence: SQLite.

## 6. Important paths and local commands

Project root:

``` powershell
D:\D_code
```

Backend:

``` powershell
cd D:\D_code
python -m uvicorn backend.app:app --reload
```

Frontend, in a separate terminal:

``` powershell
cd D:\D_code\frontend
npm run dev
```

Local addresses: - Frontend: `http://localhost:5173/` - Backend:
`http://127.0.0.1:8000/` - API docs: `http://127.0.0.1:8000/docs`

Key files: - `backend\app.py` - `analyzer\integrated_engine.py` -
`explainer\explain.py` - `explainer\groq_explainer.py` -
`explainer\report_generator.py` - `explainer\output_predictor.py` -
`explainer\pdf_generator.py` - `frontend\src\App.jsx` -
`frontend\src\App.css`

## 7. Development notes

-   Make small changes and test after each change.
-   Preserve the working analysis, CFG, and PDF functionality.
-   Keep analyzer findings as the source of technical facts.
-   Do not expose Groq API keys in frontend code or commit secrets.
-   Before modifying a key file, make a backup or commit a known-good
    version.
-   The key files were backed up to `D:\D_code_backup` on 27
    December 2026. Verify the backup contents before relying on it.

## 8. Resume point

When development resumes, implement History and My Reports persistence
in a separate phase: 1. Inspect the current backend and frontend files.
2. Design the SQLite schema and API endpoints. 3. Implement and test
backend persistence. 4. Connect automatic History recording. 5. Add Save
Report and saved-report retrieval. 6. Connect the existing My Reports
and History pages. 7. Test that stored data survives refreshes and
backend restarts.

Do not assume authentication or notes management is part of the current
product scope.
