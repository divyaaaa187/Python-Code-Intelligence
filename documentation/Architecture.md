# D\*CODE --- Architecture

**Version:** 1.0\
**Last updated:** 27 December 2026

## 1. High-level architecture

D\*CODE uses a React frontend, a Python FastAPI backend, a static
analysis engine, an explanation layer, and a PDF-generation component.

``` text
                         USER
                          |
                          v
                React + Vite Frontend
                (D*CODE workspace)
                          |
                 HTTP / JSON requests
                          |
                          v
                   FastAPI Backend
                    backend/app.py
                          |
             +------------+-------------+
             |                          |
             v                          v
      Analysis Request             PDF Request
             |                          |
             v                          v
    Integrated Analysis Engine     PDF Generator
             |
             v
       14 Analysis Areas
             |
             v
     Structured Analyzer Results
             |
             v
       Explanation Layer
       (Groq-assisted wording)
             |
             v
       13-section Report
             |
             +------> JSON response to frontend
             |
             +------> CFG image data
                          |
                          v
                  React report display
                          |
                          v
                   PDF export flow
```

## 2. Main request flows

### 2.1 Code analysis

1.  The user enters Python code in the React editor.
2.  The frontend sends a JSON request to `POST /analyze`.
3.  FastAPI validates and processes the request.
4.  The integrated analysis engine runs the analysis components.
5.  The explanation/report layer creates the structured report.
6.  The API returns a response containing summary data, analyzer
    results, and report sections.
7.  React renders the summary, complexity information, detailed report
    sections, and CFG images.

### 2.2 PDF generation

1.  The user requests View PDF or Download PDF after a successful
    analysis.
2.  The frontend sends `source_code` and the report object to
    `POST /generate-pdf`.
3.  The backend PDF generator creates the PDF.
4.  The frontend opens the returned PDF blob or triggers a download.

### 2.3 Planned persistence flow

History and My Reports are not yet implemented with database
persistence.

A later implementation may add: - Database models and CRUD operations in
the backend. - Automatic History creation after a successful analysis. -
An explicit Save Report action. - APIs to list, retrieve, and delete
saved records. - Frontend pages that consume those APIs.

SQLite is the proposed initial database for a local/single-instance
version. The database schema and API contract must be designed before
implementation.

## 3. Technology stack

  -----------------------------------------------------------------------
  Layer                   Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Frontend                React                   User interface and
                                                  component state

  Frontend tooling        Vite                    Development server and
                                                  frontend build

  Frontend language       JavaScript / JSX        UI logic

  Backend                 Python                  Analysis and report
                                                  processing

  API framework           FastAPI                 HTTP endpoints and
                                                  request handling

  Static analysis         Python AST-based        Extract program facts
                          analysis components     and relationships

  Explanation             Groq API                Human-readable phrasing
                                                  based on analyzer
                                                  findings

  Graph visualisation     Graphviz                Generate Control Flow
                                                  Graph images

  PDF generation          ReportLab               Create downloadable
                                                  analysis PDFs

  Testing                 pytest                  Backend automated tests

  Proposed persistence    SQLite                  Future History and My
                                                  Reports storage
  -----------------------------------------------------------------------

## 4. Important project paths

Current project root:

``` text
D:\D_code
```

Relevant paths:

``` text
D_code/
├── analyzer/
│   └── integrated_engine.py
├── backend/
│   └── app.py
├── explainer/
│   ├── explain.py
│   ├── groq_explainer.py
│   ├── report_generator.py
│   ├── output_predictor.py
│   └── pdf_generator.py
├── frontend/
│   ├── public/
│   └── src/
│       ├── App.jsx
│       └── App.css
├── outputs/
│   └── cfg/
├── tests/
├── main.py
└── .venv/
```

This is a high-level map of the known important paths, not a guaranteed
exhaustive listing of every repository file. Confirm the actual
directory contents before moving or renaming files.

## 5. Key backend interfaces

### `POST /analyze`

Request:

``` json
{
  "code": "print('Hello D*CODE')"
}
```

The response currently contains: - `summary` - `result` - `report`

The `result` object contains the individual analyzer outputs and
metadata. The `report` contains a title and structured sections.

### `POST /generate-pdf`

Request shape:

``` json
{
  "source_code": "print('Hello D*CODE')",
  "report": {
    "title": "D*CODE Python Code Analysis Report",
    "sections": []
  }
}
```

The report above is illustrative; a real request must send the complete
report object returned by `/analyze`.

## 6. Local development addresses

-   Frontend: `http://localhost:5173/`
-   Backend: `http://127.0.0.1:8000/`
-   FastAPI interactive documentation: `http://127.0.0.1:8000/docs`

Start backend from the project root:

``` powershell
cd D:\D_code
python -m uvicorn backend.app:app --reload
```

Start frontend in a separate terminal:

``` powershell
cd D:\D_code\frontend
npm run dev
```

Run one Vite dev server for this project at a time.

## 7. Configuration and secrets

-   Keep API keys in environment variables.
-   Do not commit `.env` files or secrets to version control.
-   Do not put API keys in React frontend code.
-   Confirm environment-variable loading in the backend environment
    before testing Groq integration.

## 8. Architecture principles

-   Keep analysis facts in the static analysis engine.
-   Keep HTTP concerns in the FastAPI layer.
-   Keep explanation and report formatting separate from analyzer
    implementation.
-   Keep PDF generation separate from browser rendering.
-   Avoid unnecessary changes to the stable analysis engine when
    implementing persistence.
-   Add database functionality as a separate backend layer when History
    and My Reports are resumed.
