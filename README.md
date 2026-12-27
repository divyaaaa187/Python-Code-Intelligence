 # D*CODE — Python Code Intelligence

# Understand Python code beyond its syntax.

D*CODE is a Python Code Intelligence platform designed to analyze Python programs, uncover their internal behavior, and transform complex code analysis results into structured, beginner-friendly explanations.

It combines static code analysis, control flow visualization, data flow tracking, complexity analysis, and AI-assisted explanations to help developers understand how their Python programs work.

## 🎥 Project Demonstration

Watch D*CODE in action!

[▶ Watch D*CODE Demo](demo/Dcode_demo_recording.mp4)


# Overview

Understanding a Python program involves more than reading its syntax. Developers need to understand how data moves, how functions interact, how objects change, how decisions influence execution, and how different parts of a program connect.

# D*CODE addresses this challenge through a collection of static analysis techniques and an interactive web interface.

Users can submit Python code and receive a detailed analysis report containing structural insights, execution-related information, complexity measurements, and Control Flow Graphs (CFGs).

The platform also generates downloadable PDF reports for documentation and learning purposes.

# Key Features
## 1. Comprehensive Python Code Analysis

\- Python source code parsing and structural analysis.

\- Function, class, and code structure identification.

\- Import and function call analysis.

\- Data flow and variable tracking.

\- Points-to analysis.

\- Object mutation analysis.

\- Interprocedural analysis.

\- Program slicing.

\- Code quality insights.

## 2. Control Flow Graph Visualization

\- Generates Control Flow Graphs for Python programs.

\- Visualizes conditional branches and execution paths.

\- Helps understand the logical structure of functions and programs.

## 3. Complexity Analysis

\- Estimates time complexity.

\- Estimates space complexity.

\- Identifies loops and nested loop depth.

\- Calculates cyclomatic complexity.

\- Identifies decision points.

## 4. AI-Assisted Code Explanations

\- Uses Groq-powered language model integration.

\- Converts technical analysis results into human-readable explanations.

\- Helps beginners understand complex programming concepts.

\- Uses static analyzer results as the factual foundation for explanations.

## 5. Structured Analysis Reports

D\*CODE generates a detailed report with 13 sections:

1\. Code Overview

2\. Source Code

3\. Function Description

4\. Input Parameters

5\. Function Calls

6\. Imports

7\. Code Structure

8\. Algorithm / Processing Pattern

9\. Input → Processing → Output

10\. How the Code Works

11\. Time Complexity

12\. Space Complexity

13\. Control Flow Graph

## 6. PDF Report Generation

\- Generates downloadable PDF reports.

\- Includes structured explanations and analysis results.

\- Supports Control Flow Graph visualizations in reports.

## 7. Interactive Web Dashboard

\- Code input and analysis interface.

\- Analysis summary cards.

\- Expandable report sections.

\- Control Flow Graph previews.

\- PDF viewing and downloading.


## Technology Stack



| Component                         | Technology                                  |

|-----------------------------------|---------------------------------------------|

| Programming Language              | Python                                      |

| Frontend                          | React.js                                    |

| Frontend Build Tool               | Vite                                        |

| Backend                           | FastAPI                                     |

| Code Analysis                     | Python AST and custom static analyzers      |

| AI Integration                    | Groq API                                    |

| Language Model                    | openai/gpt-oss-20b                          |

| Graph Visualization               | Graphviz                                    |

| PDF Generation                    | ReportLab                                   |

| Testing                           | Pytest                                      |

| Version Control                   | Git and GitHub                              |




## System Architecture
# D*CODE follows a modular architecture that separates the user interface, backend services, static analysis engine, explanation layer, and report generation.



```text

&#x20;                   USER

&#x20;                     |

&#x20;                     v

&#x20;            REACT + VITE FRONTEND

&#x20;                     |

&#x20;                     v

&#x20;               FASTAPI BACKEND

&#x20;                     |

&#x20;                     v

&#x20;          INTEGRATED ANALYSIS ENGINE

&#x20;                     |

&#x20;         +-----------+-----------+

&#x20;         |                       |

&#x20;         v                       v

&#x20;   STATIC ANALYZERS       ANALYSIS RESULTS

&#x20;         |                       |

&#x20;         +-----------+-----------+

&#x20;                     |

&#x20;         +-----------+-----------+

&#x20;         |                       |

&#x20;         v                       v

&#x20;   GROQ EXPLANATIONS       GRAPHVIZ CFG

&#x20;         |                       |

&#x20;         +-----------+-----------+

&#x20;                     |

&#x20;                     v

&#x20;             REPORT GENERATOR

&#x20;                     |

&#x20;            +--------+--------+

&#x20;            |                 |

&#x20;            v                 v

&#x20;       WEB REPORT         PDF REPORT

```



## Analysis Modules
The analysis engine consists of specialized modules covering:
\- Source parsing

\- Program structure

\- Data flow

\- Points-to analysis

\- Object mutations

\- Advanced data flow

\- Interprocedural analysis

\- Control flow

\- Complexity

\- Control Flow Graph generation

\- CFG data flow

\- Control dependencies

\- Program slicing

\- Code quality



# Design principle: Static analysis is the source of technical findings. The AI explanation layer focuses on making those findings understandable rather than replacing the underlying analysis.

## Project Structure

D\_CODE/

│

├── analyzer/                  # Static analysis modules

├── backend/                   # FastAPI application

├── documentation/             # Project documentation

├── engine/                    # Integrated analysis engine

├── examples/                   # Python validation examples

├── explainer/                  # AI explanations and PDF generation

├── frontend/                   # React + Vite application

├── scripts/                    # Utility and validation scripts

├── tests/                       # Automated test suite

├── outputs/                     # Generated analysis outputs (local)

│

├── main.py                      # Main application entry point

├── requirements.txt             # Python dependencies

├── .gitignore

└── README.md


# Getting Started



Follow these steps to run D\*CODE locally.

## Prerequisites
Make sure you have installed:

\- Python 3.11 or later

\- Node.js and npm

\- Git

\- Graphviz

## 1. Clone the Repository
```bash

git clone https://github.com/divyaaaa187/Python-Code-Intelligence.git

cd Python-Code-Intelligence

```
## 2. Set Up the Python Environment
Create a virtual environment:

```bash

python -m venv .venv

```

Activate it on Windows PowerShell:
```powershell

.venv\\Scripts\\Activate.ps1

```

Install the Python dependencies:
```bash

pip install -r requirements.txt

```

## 3. Configure the Groq API
Create a `.env` file in the project root if your local setup uses environment-file loading.

Add:
```env

GROQ\_API\_KEY=your\_groq\_api\_key

```

Replace the placeholder with your own API key.
# Important: Never commit your `.env` file or expose your API key publicly.

## 4. Start the Backend

From the project root:
```bash

python -m uvicorn backend.app:app --reload

```

The backend will be available at:
```text

http://127.0.0.1:8000

```

FastAPI documentation:
```text

http://127.0.0.1:8000/docs

```

## 5. Start the Frontend
Open another terminal:
```bash

cd frontend

npm install

npm run dev

```

The frontend will be available at:
```text

http://localhost:5173

```

# You can now open D\*CODE in your browser and start analyzing Python programs.
\---

# Running Tests
D\*CODE uses Pytest for automated testing.
From the project root, execute:
```bash

pytest -v

```

# This runs the available test suite for the analysis modules and supporting components.

# Current Project Status
The core D\*CODE analysis platform is implemented.

| Feature                     | Status                        |

|-----------------------------|-------------------------------|

| Python Static Analysis      | Completed                     |

| Integrated Analysis Engine  | Completed                     |

| Data Flow Analysis          | Completed                     |

| Points-to Analysis          | Completed                     |

| Object Mutation Analysis    | Completed                     |

| Interprocedural Analysis    | Completed                     |

| Control Flow Graphs         | Completed                     |

| Complexity Analysis         | Completed                     |

| Program Slicing             | Completed                     |

| AI-Assisted Explanations    | Completed                     |

| Interactive Web Dashboard   | Completed                     |

| PDF Report Generation       | Completed                     |

| Persistent Analysis History | Planned                       |

| Saved Reports Management    | Planned                       |



# Future Improvements
Potential future development includes:

\- Persistent analysis history using a database.

\- Saved report management.

\- Improved report organization and retrieval.

\- Additional analysis capabilities.

\- Further improvements to the user experience.


# Why D\*CODE?
# D*CODE aims to make program understanding more accessible by connecting multiple dimensions of code analysis in one platform.


Instead of simply identifying what a Python program contains, it helps explain how the program is structured, how information flows through it, how its components interact, and how its logic can be understood.

# D*CODE — From Code to Understanding.

# Author
# Divya
# B.Tech — Artificial Intelligence and Data Science
# GitHub: \[@divyaaaa187](https://github.com/divyaaaa187)
