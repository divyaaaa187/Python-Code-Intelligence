# D\*CODE --- Product Requirements Document (PRD)

**Product:** D\*CODE --- Python Code Intelligence\
**Version:** 1.0\
**Document status:** Initial product documentation\
**Last updated:** 27 December 2026

## 1. Product overview

D\*CODE is a Python code intelligence platform that helps users
understand Python programs through static analysis, structured insights,
visual control-flow graphs, beginner-friendly explanations, and
downloadable PDF reports.

Users paste Python source code into the web workspace and request an
analysis. The backend runs a collection of static analyzers. Their
structured findings are used to produce a report, while Groq is used to
help express selected findings in readable language. The platform also
generates Control Flow Graph (CFG) visuals and PDF reports.

## 2. Problem statement

Reading unfamiliar Python code can be difficult, particularly for
learners who need to understand how a program is structured, how values
move through it, how functions interact, and how control moves between
branches and loops.

Traditional code editors and basic syntax tools do not necessarily
combine these explanations into one accessible report. D\*CODE aims to
bring these insights together in a single workflow.

## 3. Product goals

-   Explain Python programs in a structured, approachable way.
-   Identify program structure, functions, classes, imports, calls, and
    variables.
-   Analyse data flow, control flow, dependencies, object mutations, and
    program slices.
-   Estimate time and space complexity and report relevant complexity
    measures.
-   Visualise control flow using generated CFG diagrams.
-   Generate a detailed report that can be viewed in the browser and
    exported as a PDF.
-   Keep analysis findings grounded in the static analysis engine rather
    than allowing an LLM to invent technical facts.

## 4. Target users

-   Students learning Python and software engineering.
-   Beginners who want help understanding unfamiliar code.
-   Developers who need a quick structured overview of a Python program.
-   Educators demonstrating program structure, data flow, control flow,
    and complexity.

## 5. Core features --- MVP

### 5.1 Code input and analysis

-   Provide a Python code editor/input area.
-   Submit code to the FastAPI backend.
-   Display progress, validation errors, and analysis errors.
-   Return structured analysis results.

### 5.2 Static analysis

The integrated engine currently coordinates 14 analysis areas:

1.  Source analysis
2.  Structure analysis
3.  Data-flow analysis
4.  Points-to analysis
5.  Object-mutation analysis
6.  Advanced data-flow analysis
7.  Interprocedural analysis
8.  Control-flow analysis
9.  Complexity analysis
10. Control Flow Graph generation
11. CFG data-flow analysis
12. Control-dependency analysis
13. Program slicing
14. Code-quality analysis

The engine also returns metadata.

### 5.3 Human-readable explanations

-   Present a structured report with beginner-friendly explanations.
-   Use analyzer results as the source of technical facts.
-   Use Groq to help phrase explanations, not to replace or fabricate
    analyzer findings.

### 5.4 Analysis report

The current report is organised into 13 sections:

1.  Code Overview
2.  Source Code
3.  Function Description
4.  Input Parameters
5.  Function Calls
6.  Imports
7.  Code Structure
8.  Algorithm / Processing Pattern
9.  Input → Processing → Output
10. How the Code Works
11. Time Complexity
12. Space Complexity
13. Control Flow Graph

### 5.5 Visualisation and export

-   Display generated CFG images in the report.
-   Allow users to view a generated PDF.
-   Allow users to download a generated PDF.

## 6. Current product boundary

The core code-analysis workflow, report display, CFG display, and PDF
export are working in the current local development build.

The following workspace pages exist as interface placeholders but are
not yet backed by persistent storage: - **History:** automatically
recorded previous analyses. - **My Reports:** user-selected reports
saved for later access.

These two features are intentionally deferred to a later development
phase. SQLite has been recommended as a possible first persistence
layer, but database implementation is not yet complete.

Authentication, multi-user accounts, cloud synchronisation, and notes
management are not confirmed as current MVP requirements. Do not
represent them as implemented.

## 7. MVP success criteria

-   A user can enter Python code and request an analysis.
-   The backend returns structured analysis data.
-   The frontend displays the analysis summary and detailed report.
-   CFG diagrams appear correctly when returned.
-   PDF viewing and downloading work.
-   Explanations remain consistent with the underlying analysis results.
-   Errors are communicated without crashing the frontend.

## 8. Future considerations

-   Persistent analysis History.
-   Saved My Reports with custom names.
-   Reopen and delete saved reports.
-   Database-backed storage, initially considering SQLite.
-   Optional user accounts if a multi-user deployment is later required.
-   More visual analytics and report-management improvements.
