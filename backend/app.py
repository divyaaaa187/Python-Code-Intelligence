import ast
import asyncio
import dataclasses
import json
import logging
import os
import tempfile

from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from fastapi.middleware.cors import CORSMiddleware
from analyzer.integrated_engine import IntegratedAnalysisEngine
from explainer.report_generator import generate_report
from explainer.pdf_generator import generate_pdf
from pydantic import BaseModel, Field

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MAX_CODE_CHARS = 20_000

# Allows time for analyzer execution and Groq batches.
TIMEOUT_SECONDS = 150

logger = logging.getLogger(__name__)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="D*CODE API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

executor = ThreadPoolExecutor(max_workers=2)

# --------------------------------------------------
# API REQUEST MODELS
# --------------------------------------------------

class AnalyzeRequest(BaseModel):
    code: str = Field(
        ...,
        min_length=1,
        max_length=MAX_CODE_CHARS
    )


class PDFRequest(BaseModel):
    report: dict

    source_code: str = Field(
        default="",
        max_length=MAX_CODE_CHARS
    )


# --------------------------------------------------
# JSON SERIALIZATION
# --------------------------------------------------

def to_jsonable(obj, depth=0):

    if depth > 40:
        return str(obj)

    if obj is None or isinstance(
        obj, (str, int, float, bool)
    ):
        return obj

    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):

        return {
            field.name: to_jsonable(
                getattr(obj, field.name),
                depth + 1
            )
            for field in dataclasses.fields(obj)
        }

    if isinstance(obj, dict):

        return {
            str(key): to_jsonable(value, depth + 1)
            for key, value in obj.items()
        }

    if isinstance(obj, (list, tuple)):

        return [
            to_jsonable(value, depth + 1)
            for value in obj
        ]

    if isinstance(obj, (set, frozenset)):

        return [
            to_jsonable(value, depth + 1)
            for value in sorted(obj, key=str)
        ]

    if isinstance(obj, ast.AST):

        try:
            return ast.unparse(obj)

        except Exception:
            return type(obj).__name__

    if hasattr(obj, "__dict__"):

        return {
            key: to_jsonable(value, depth + 1)
            for key, value in vars(obj).items()
            if not key.startswith("_")
        }

    return str(obj)


# --------------------------------------------------
# COMPLETE ANALYSIS AND REPORT PIPELINE
# --------------------------------------------------

def run_analysis(code: str):

    logger.info("Starting D*CODE analysis.")

    # STEP 1: Run all integrated analyzers.
    engine = IntegratedAnalysisEngine()

    result = engine.analyze(code)

    summary = None

    try:
        summary = engine.get_summary()

    except Exception:
        logger.warning("Analyzer summary unavailable.")

    if result is None:
        result, summary = summary, None

    logger.info("Analyzer execution completed.")

    # STEP 2: Generate the complete report.
    # This internally calls:
    # AST Explainer -> Groq -> Report Generator

    logger.info("Generating D*CODE report.")

    report = generate_report(
        code,
        analysis_result=result
    )

    logger.info("D*CODE report generated successfully.")

    # Return all three outputs.
    return result, summary, report


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    return {
        "status": "ok"
    }


# --------------------------------------------------
# CODE ANALYSIS ENDPOINT
# --------------------------------------------------

@app.post("/analyze")
async def analyze(payload: AnalyzeRequest):

    code = payload.code

    # Check Python syntax.
    try:
        ast.parse(code)

    except SyntaxError as error:
        raise HTTPException(
            status_code=422,
            detail={
                "type": "syntax_error",
                "message": error.msg,
                "line": error.lineno,
                "column": error.offset
            }
        )

    loop = asyncio.get_running_loop()

    try:
        result, summary, report = await asyncio.wait_for(

            loop.run_in_executor(
                executor,
                run_analysis,
                code
            ),

            timeout=TIMEOUT_SECONDS
        )

    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=408,
            detail="Analysis and report generation took too long."
        )

    except Exception:
        logger.exception("D*CODE analysis pipeline failed.")

        raise HTTPException(
            status_code=500,
            detail="Analysis or report generation failed."
        )

    return {
        "schema_version": "1.0",
        "result": to_jsonable(result),
        "summary": to_jsonable(summary),
        "report": to_jsonable(report)
    }
# --------------------------------------------------
# PDF GENERATION ENDPOINT
# --------------------------------------------------

@app.post("/generate-pdf")
async def generate_report_pdf(payload: PDFRequest):

    report = payload.report
    source_code = payload.source_code

    if not isinstance(report.get("sections"), list):
        raise HTTPException(
            status_code=422,
            detail="Report must contain a sections list."
        )

    pdf_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False
        ) as temp_file:
            pdf_path = temp_file.name

        loop = asyncio.get_running_loop()

        await loop.run_in_executor(
            executor,
            generate_pdf,
            report,
            source_code,
            pdf_path
        )

        if not os.path.isfile(pdf_path):
            raise RuntimeError("PDF generation failed.")

        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename="dcode_analysis_report.pdf",
            background=BackgroundTask(
                os.remove,
                pdf_path
            )
        )

    except Exception:
        if pdf_path and os.path.exists(pdf_path):
            os.remove(pdf_path)

        logger.exception("PDF generation failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate PDF report."
        )