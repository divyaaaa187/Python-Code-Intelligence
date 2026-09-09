# Python Code Intelligence System

## Project Overview

The Python Code Intelligence System is a Python-based code analysis and automatic documentation system designed to understand Python source code and generate structured technical documentation from it.

The system accepts Python source code as input and performs static analysis using Python's Abstract Syntax Tree (AST). It identifies important structural elements of the program such as functions, parameters, variables, loops, conditions, return statements, function calls, imports and recursion.

The analyzed code is then examined for common algorithmic and processing patterns, followed by time and space complexity estimation. Finally, the extracted information is converted into a structured natural-language documentation report that can be generated in both TXT and PDF formats.

The system is also evaluated using the Python portion of the CodeSearchNet dataset.

---

# Problem Statement

Understanding and documenting source code manually can be time-consuming, especially when working with large collections of programs.

Traditional documentation requires a developer to manually inspect the source code, understand its structure, identify the algorithm being used, determine its complexity and then write technical documentation.

The purpose of this project is to automate this process by creating a Python-based code intelligence pipeline that can:

- Understand the structural elements of Python code.
- Identify functions, parameters, loops, conditions and function calls.
- Detect common algorithmic and processing patterns.
- Estimate time and space complexity.
- Generate structured technical documentation.
- Produce TXT and PDF reports.
- Evaluate the analysis system on real-world Python functions from CodeSearchNet.

---

# How the System Works

The complete processing pipeline is:

```text
Python Source Code
        |
        v
AST Parsing
        |
        v
Code Structure Analysis
        |
        +---- Functions
        +---- Parameters
        +---- Variables
        +---- Loops
        +---- Conditions
        +---- Function Calls
        +---- Imports
        +---- Recursion
        |
        v
Algorithm / Processing Pattern Detection
        |
        v
Time & Space Complexity Analysis
        |
        v
Structured Documentation Generation
        |
        v
TXT / PDF Report

#System Architecture

                    +----------------------+
                    |    Python Code       |
                    +----------+-----------+
                               |
                               v
                    +----------------------+
                    |    AST Analyzer      |
                    |   code_analyzer.py   |
                    +----------+-----------+
                               |
              +----------------+----------------+
              |                |                |
              v                v                v
       Code Structure     Algorithm       Complexity
          Analysis         Detection        Analysis
              |                |                |
              +----------------+----------------+
                               |
                               v
                    +----------------------+
                    | Documentation        |
                    | Generator             |
                    +----------+-----------+
                               |
                               v
                    +----------------------+
                    | Report Generator     |
                    +----------+-----------+
                               |
                    +----------+----------+
                    |                     |
                    v                     v
                  TXT                   PDF


Dataset - CodeSearchNet

The project uses the Python portion of the CodeSearchNet dataset.

The dataset contains real-world Python functions collected from open-source repositories.

The dataset used in this project contains:

455,243 Python functions
13 columns
Separate train, validation and test partitions represented through the partition field.

The main fields used by the project include:

Field	Description
repo	Repository containing the function
path	File path of the function
func_name	Function name
code	Python source code
docstring	Original documentation associated with the function
summary	Short generated summary
partition	Train, validation or test partition

The dataset was used primarily for evaluating the code analysis and documentation capabilities of the system.

The existing dataset partitions were preserved rather than creating a new random train/test split.

Data Preprocessing

Before evaluation, the dataset was cleaned and prepared for analysis.

The preprocessing included:

Removing functions with extremely short documentation by keeping docstrings with at least 20 characters.
Preserving the original CodeSearchNet train, validation and test partitions.
Keeping the source code and corresponding documentation together.
Retaining useful metadata such as repository, file path and function name.
Checking for duplicate code records.
Checking missing values in the dataset.

The processed dataset was then used for code analysis and documentation evaluation.

AST-Based Code Analysis

The core of the system uses Python's Abstract Syntax Tree (AST).

AST parsing converts Python source code into a structured representation that can be traversed programmatically.

The analyzer extracts:

Function names
Function parameters
Local variables
Function calls
Imports
Loops
Conditional statements
Return statements
Recursive calls

AST analysis allows the system to understand the structure of the program without executing the submitted code.

Algorithm / Processing Pattern Detection

After structural analysis, the system examines the AST representation to identify common algorithmic or processing patterns.

The current detector recognizes patterns such as:

Detected Pattern	Example
Basic Processing	Simple arithmetic or direct computation
Loop-based Processing	Single-loop traversal
Linear Traversal / Aggregation	Iterating through data and accumulating results
Linear Search / Traversal	Searching elements sequentially
Nested Loop Processing	Multiple nested loops
Sorting Algorithm	sorted() or .sort()
Recursive Algorithm	Function calling itself
Binary Search Pattern	Midpoint and search-range update pattern

The complexity analyzer estimates the time complexity of the analyzed Python code using structural patterns.

Examples include:

O(1)
O(n)
O(n^2)
O(n^3)
O(n^4)
O(n log n)
O(log n)

The system identifies patterns such as:

No loop or recursion
Single-loop traversal
Nested loops
Sorting operations
Binary search patterns
Recursive functions

The complexity analysis is a static heuristic estimation. It is intended to identify common complexity patterns and should not be interpreted as a mathematically exact complexity proof for every possible Python program.

Space Complexity Analysis

The system also estimates space complexity based on structural characteristics of the program.

The analyzer considers factors such as:

Additional data structures
Growing collections
List, set and dictionary creation
Data structure mutation
Recursive call stacks

For recursive programs, the system can identify that additional stack memory may be required because of recursive calls.

The space complexity estimation is also heuristic and is intended to provide a useful static approximation.

Documentation Generation

The documentation generator converts the information extracted from the source code into a structured technical report.

The generated report contains the following sections:

1. CODE OVERVIEW
2. SOURCE CODE
3. FUNCTION DESCRIPTION
4. INPUT PARAMETERS
5. FUNCTION CALLS
6. IMPORTS
7. CODE STRUCTURE
8. ALGORITHM / PROCESSING PATTERN
9. INPUT -> PROCESSING -> OUTPUT
10. HOW THE CODE WORKS
11. TIME COMPLEXITY
12. SPACE COMPLEXITY

The documentation is generated from the actual structural analysis of the submitted source code.

For example, if the system detects:

Function:
binary_search

Parameters:
arr, target

Loop:
1

Conditions:
2

Algorithm:
Binary Search Pattern

Time Complexity:
O(log n)

these details are incorporated into the generated documentation.

NLP Component

The project includes a natural-language documentation generation component.

The purpose of this component is to convert the information extracted from source code into human-readable technical explanations.

For example, instead of only returning:

Loops: 1
Conditions: 0
Time Complexity: O(n)

the documentation generator produces an explanation such as:

The code processes data iteratively using a loop.

The estimated time complexity is O(n).
The code contains a single detected traversal, so processing
can grow approximately linearly with the input size.

Therefore, the NLP aspect of the project is focused on transforming structured program-analysis information into natural-language technical documentation.

CodeT5 Experiment

CodeT5 was also investigated during the project as a possible neural code-to-text documentation model.

The model explored was:

Salesforce/codet5-small

The experiment examined whether a pretrained CodeT5 model could directly generate documentation from Python code.

However, the pretrained model did not provide satisfactory instruction-style documentation generation without task-specific fine-tuning.

A small fine-tuning experiment was therefore explored, but the final system does not depend on the trained CodeT5 model.

The final pipeline instead uses deterministic AST-based analysis and a structured documentation generator.

This design provides a more transparent and explainable system because every generated documentation element can be traced back to an extracted property of the source code.

Evaluation Methodology

The system was evaluated using Python functions from the CodeSearchNet test partition.

The evaluation was divided into two major parts:

Code Analysis Evaluation
        +
Documentation Evaluation

For code analysis, 500 functions were sampled from the CodeSearchNet test partition.

For documentation evaluation, 100 successfully analyzed functions were used.

The original CodeSearchNet docstrings were used as reference documentation for the text-based evaluation.

Code Analysis Evaluation

A sample of:

500 functions

was analyzed automatically.

The results were:

Total records:             500
Successfully analyzed:     496
Failed records:              4

Success rate:             99.20%
Failure rate:              0.80%

The result demonstrates that the AST-based analysis pipeline successfully parsed and analyzed 496 out of 500 functions.

The four failed records were syntax/parsing failures.

The resulting success rate was:

99.20%

This indicates that the analyzer was able to process the large majority of the sampled CodeSearchNet functions successfully.

Analysis Evaluation Count

The following result confirms the evaluation sample size and successful analysis count:

Total evaluation samples: 500
Successfully analyzed:    496
Failed:                     4

This provides a direct view of the number of successfully processed and failed functions.

Detected Algorithm Distribution

The algorithm detector was also evaluated over the successfully analyzed functions.

The detected patterns were:

Algorithm / Pattern	Count
Basic Processing	312
Loop-based Processing	73
Linear Traversal / Aggregation	59
Nested Loop Processing	20
Linear Search / Traversal	16
Sorting Algorithm	13
Recursive Algorithm	3

The largest category was Basic Processing, with 312 functions.

Loop-based Processing was detected in 73 functions, while Linear Traversal / Aggregation was detected in 59 functions.

The detector also identified more specific patterns including nested loops, linear search, sorting and recursion.

These results show how the AST-based rules classify different structural patterns found in real Python functions.

Generated Documentation

The system produces a complete structured report from the analyzed Python source code.

The generated report contains the original source code together with automatically extracted information.

The report begins with a code overview and identifies the functions present in the submitted program.

It then includes the original source code so that the documentation can be directly connected to the implementation being analyzed.

Function Description

The generated documentation identifies the detected function and its processing pattern.

It also identifies function calls such as:

LoggingMixin
Series
append
timestamp
to_datetime
warning

The imports used by the source code are also analyzed.

This allows the generated report to provide a more complete structural view of the program.

Code Structure and Algorithm Explanation

The generated documentation summarizes important structural properties:

Loops detected: 1
Conditions detected: 0
Return statements: 2
Recursive: No

It then reports the detected algorithm or processing pattern.

For example:

Loop-based Processing

Explanation:
The code processes data iteratively using a loop.

This makes the report more useful than a simple source-code summary because it explains both the detected structure and the corresponding processing pattern.

Input -> Processing -> Output

The generated report also represents the overall flow of the function:

INPUT
   |
   v
PROCESSING
   |
   v
OUTPUT

TXT and PDF Report Generation

The final system generates the technical documentation in both TXT and PDF formats.

The report follows the same structured organization in both outputs.

The PDF report is generated using ReportLab and preserves the source code and documentation sections in a readable format.

The generated report contains:

CODE OVERVIEW
SOURCE CODE
FUNCTION DESCRIPTION
INPUT PARAMETERS
FUNCTION CALLS
IMPORTS
CODE STRUCTURE
ALGORITHM / PROCESSING PATTERN
INPUT -> PROCESSING -> OUTPUT
HOW THE CODE WORKS
TIME COMPLEXITY
SPACE COMPLEXITY