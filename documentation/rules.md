# D\*CODE --- Development Rules

**Version:** 1.0\
**Last updated:** 27 December 2026

## 1. General principles

1.  Preserve working functionality. Make small, testable changes.
2.  Understand the existing implementation before editing it.
3.  Do not rewrite stable modules without a clear reason.
4.  Keep responsibilities separated between frontend, API, analyzers,
    explanations, reports, and PDF generation.
5.  Prefer readable, maintainable code over clever shortcuts.
6.  Handle errors explicitly and show useful messages to the user.
7.  Verify changes in the running application, not only by assuming the
    code is correct.
8.  Update this documentation when architecture, dependencies, or
    product behaviour materially changes.

## 2. Technology and coding standards

### 2.1 Python

-   Use clear, descriptive function and variable names.
-   Follow consistent indentation and Python style.
-   Keep functions focused on one responsibility.
-   Validate external input at API boundaries.
-   Avoid swallowing exceptions silently.
-   Keep dependencies explicit and use the project's virtual
    environment.
-   Add or update pytest tests for backend behaviour changes.

### 2.2 React and JavaScript

-   Use functional React components and hooks consistently with the
    existing codebase.
-   Keep state declarations and event-handler functions inside the
    correct component scope.
-   Avoid nesting top-level event handlers inside unrelated handlers.
-   Use clear component and CSS class names.
-   Handle loading, success, empty, and error states.
-   Check browser Console and Vite terminal after frontend changes.
-   Avoid duplicating API request logic unnecessarily.

### 2.3 API standards

-   Use JSON for structured request and response bodies.
-   Keep request field names consistent between frontend and backend.
-   Return meaningful HTTP errors.
-   Do not expose stack traces, API keys, or internal secrets to users.
-   Keep endpoint contracts documented when they change.

## 3. Analysis and AI rules

-   Static analyzer outputs are the authoritative source of
    program-analysis facts.
-   Groq may improve clarity and readability, but must not invent
    functions, variables, dependencies, complexity values, or execution
    behaviour.
-   Do not describe a static estimate as a guaranteed runtime
    measurement.
-   Clearly distinguish a detected fact from a possible issue or
    heuristic.
-   Preserve traceability between report explanations and analyzer
    results.
-   If an analyzer cannot establish a fact, the report should
    communicate uncertainty rather than fabricate an answer.

## 4. Project structure rules

Keep modules in their appropriate areas:

-   `analyzer/`: static analysis engine and analysis components.
-   `backend/`: FastAPI routes, request handling, and backend
    integration.
-   `explainer/`: explanations, report construction, output prediction,
    and PDF generation.
-   `frontend/src/`: React application and styles.
-   `frontend/public/`: static frontend assets.
-   `outputs/`: generated outputs such as CFG images.
-   `tests/`: automated tests.

Do not move files between these areas without checking imports, paths,
and tests.

## 5. Frontend design rules

-   Preserve the established D\*CODE visual identity.
-   Use reusable CSS classes and avoid unnecessary inline styling.
-   Ensure buttons have clear disabled/loading states.
-   Keep report content readable and navigable.
-   Ensure CFG images remain visible and correctly use their returned
    data URL.
-   Keep the landing page, analysis workspace, My Reports, and History
    navigation consistent.

## 6. Security and configuration

-   Never hard-code API keys or credentials.
-   Keep secrets in environment variables.
-   Do not commit `.env`, virtual environments, `node_modules`, caches,
    or generated private data.
-   Validate code and report payloads received by the backend.
-   If authentication is introduced in a future phase, define identity,
    access control, session/token handling, and data ownership before
    implementing it.

## 7. Testing and change workflow

For each meaningful change:

1.  Back up or commit the working version.
2.  Inspect the relevant existing code.
3.  Make one focused change at a time.
4.  Run relevant automated tests.
5.  Start/reload the backend if backend code changed.
6.  Check the Vite terminal if frontend code changed.
7.  Test the feature in the browser.
8.  Test error and empty states where relevant.
9.  Update `memory.md` and `task.md` when project status changes.

## 8. Current scope boundaries

-   Core code analysis, report display, CFG display, and PDF export are
    working in the current local build.
-   History and My Reports persistence are deferred.
-   Authentication is not currently implemented and is not a confirmed
    MVP requirement.
-   Notes management is not currently a defined D\*CODE feature. Do not
    add it to the scope without a product decision.
