# D\*CODE --- Task Plan

**Version:** 1.0\
**Last updated:** 27 December 2026

This file separates completed work from deferred and optional work. It
is a project task tracker, not a claim that every listed feature has
been implemented.

## 1. Project setup

### Completed

-   [x] Python project and virtual environment established.
-   [x] FastAPI backend created and run locally.
-   [x] React + Vite frontend created and run locally.
-   [x] Frontend-to-backend communication established.
-   [x] Graphviz configured for CFG generation.
-   [x] ReportLab configured for PDF generation.
-   [x] Groq integration configured through an environment variable.
-   [x] Existing project backup created at `D:\D_code_backup` for key
    frontend/backend files.

### Maintenance / verify when needed

-   [ ] Confirm setup instructions against the current dependency files.
-   [ ] Ensure secrets and local environment files are excluded from
    version control.
-   [ ] Keep one Vite development server running for the project.

## 2. Core product implementation

### Completed

-   [x] Code input workspace.
-   [x] Integrated static analysis workflow.
-   [x] Fourteen analysis areas coordinated by the integrated engine.
-   [x] Structured report generation.
-   [x] Groq-assisted human-readable explanations.
-   [x] Thirteen report sections displayed in the frontend.
-   [x] CFG image generation and display.
-   [x] PDF viewing.
-   [x] PDF downloading.
-   [x] Functional testing with different Python code patterns.

## 3. History --- deferred

**Status: Not implemented with persistent storage. Planned for a later
phase.**

-   [ ] Choose and confirm the persistence design.
-   [ ] Add SQLite database configuration to the backend.
-   [ ] Design an analysis-history table and migration/initialisation
    approach.
-   [ ] Save a history entry after each successful analysis.
-   [ ] Add API endpoint to list history entries.
-   [ ] Add API endpoint to retrieve one analysis.
-   [ ] Add API endpoint to delete a history entry.
-   [ ] Build the History page using the existing interface.
-   [ ] Test empty, populated, and error states.
-   [ ] Verify that records remain available after restarting the
    backend and refreshing the browser.

## 4. My Reports --- deferred

**Status: Not implemented with persistent storage. Planned for a later
phase.**

-   [ ] Design a saved-report data model linked to an analysis record.
-   [ ] Add an explicit Save Report action to analysis results.
-   [ ] Allow users to provide a report name.
-   [ ] Add API endpoint to save a report.
-   [ ] Add API endpoint to list saved reports.
-   [ ] Add API endpoint to retrieve a saved report.
-   [ ] Add API endpoint to delete a saved report.
-   [ ] Build the My Reports page.
-   [ ] Support reopening a saved report, including report sections and
    CFG data.
-   [ ] Test persistence and error handling.

## 5. Authentication --- optional / not currently in scope

**Status: Not implemented. Authentication is not confirmed as an MVP
requirement.**

If D\*CODE later becomes a multi-user hosted application, first decide
whether accounts are necessary. Before implementation: - \[ \] Define
user roles and account requirements. - \[ \] Define secure
sign-up/sign-in and session/token strategy. - \[ \] Define ownership and
access rules for history and saved reports. - \[ \] Add
password/security handling only through established secure practices. -
\[ \] Test that one user cannot access another user's records.

Do not add authentication merely because it appears in a generic project
template.

## 6. Notes management

\*\*Status: Not a currently defined D\*CODE feature.\*\*

D\*CODE currently focuses on code analysis, reports, CFGs, and PDF
export. Notes management should remain out of scope unless a future
product decision introduces a feature such as user annotations attached
to analysis reports.

If approved later: - \[ \] Define the purpose and relationship of notes
to code analyses. - \[ \] Decide whether notes belong to a report, a
user, or a project. - \[ \] Define create, edit, list, and delete
behaviour. - \[ \] Design the interface and storage model. - \[ \] Add
tests and documentation.

## 7. Quality and release readiness

-   [ ] Re-run the backend test suite before a release.
-   [ ] Test the full frontend-to-backend workflow.
-   [ ] Verify CFG display for programs with multiple functions and
    branches.
-   [ ] Verify PDF output for different code examples.
-   [ ] Review error messages and loading states.
-   [ ] Review README and setup documentation.
-   [ ] Create a clean release backup or version-control tag.

## 8. Next planned development session

Resume with the deferred **History and My Reports** implementation.
Start by confirming the SQLite schema and backend API design before
modifying the frontend.
