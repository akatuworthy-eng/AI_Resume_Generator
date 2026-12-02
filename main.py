"""AI Resume Generator — FastAPI backend.

Endpoints:
  GET  /         — HTML form for resume input
  POST /generate — improves/summarizes resume text
"""

from __future__ import annotations

import os
import re
from typing import Optional

from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(title="AI Resume Generator", version="0.1.0")

# ---------------------------------------------------------------------------
# Rule-based fallback summarizer (always works, no API key needed)
# ---------------------------------------------------------------------------

COMMON_SECTION_HEADERS = {
    "experience": "Experience",
    "work experience": "Experience",
    "work history": "Experience",
    "employment": "Experience",
    "education": "Education",
    "skills": "Skills",
    "technical skills": "Skills",
    "technical": "Skills",
    "projects": "Projects",
    "summary": "Summary",
    "objective": "Objective",
    "about": "Summary",
    "certifications": "Certifications",
    "awards": "Awards",
    "publications": "Publications",
    "volunteer": "Volunteer Experience",
    "references": "References",
}


def normalize_section_header(line: str) -> str:
    """Normalize known section headers to title case."""
    stripped = line.strip().rstrip(":")
    key = stripped.lower()
    if key in COMMON_SECTION_HEADERS:
        return COMMON_SECTION_HEADERS[key]
    return stripped.title() if stripped.upper() == stripped and len(stripped) > 2 else stripped


def deterministic_improve(text: str, job_title: Optional[str] = None) -> str:
    """Rule-based resume polisher. No LLM required."""
    lines = text.splitlines()
    cleaned: list[str] = []
    prev_blank = False

    for line in lines:
        stripped = line.rstrip()

        # Collapse multiple blank lines
        if stripped == "":
            if not prev_blank:
                cleaned.append("")
            prev_blank = True
            continue
        prev_blank = False

        # Fix double spaces
        while "  " in stripped:
            stripped = stripped.replace("  ", " ")

        # Normalize section headers (lines that are short, possibly all-caps)
        tokens = stripped.split()
        if len(tokens) <= 4 and stripped == stripped.upper() and len(stripped) > 2:
            stripped = normalize_section_header(stripped)
        elif len(tokens) <= 4 and tokens and tokens[0].rstrip(":").lower() in COMMON_SECTION_HEADERS:
            stripped = normalize_section_header(stripped)

        cleaned.append(stripped)

    # Remove duplicate consecutive lines
    deduped: list[str] = []
    for line in cleaned:
        if not deduped or line != deduped[-1]:
            deduped.append(line)

    result = "\n".join(deduped).strip()

    # If a job title was provided, prepend a targeted summary line
    if job_title and job_title.strip():
        title = job_title.strip()
        summary_prefix = f"Target Role: {title}\n{'=' * 40}\n"
        # Avoid double-prefixing
        if not result.startswith("Target Role:"):
            result = summary_prefix + result

    return result


# ---------------------------------------------------------------------------
# Optional LLM-powered improvement
# ---------------------------------------------------------------------------

def llm_improve(text: str, job_title: Optional[str] = None) -> Optional[str]:
    """Try to improve the resume via OpenAI. Returns None on any failure."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        system_msg = (
            "You are a professional resume coach. Improve the user's resume "
            "for clarity, impact, and ATS-friendliness. Keep it concise. "
            "Return only the improved resume text, no commentary."
        )
        user_msg = text
        if job_title:
            user_msg = f"Target job title: {job_title}\n\nResume:\n{text}"

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=2048,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AI Resume Generator</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: #0f172a; color: #e2e8f0;
      min-height: 100vh; display: flex; align-items: center; justify-content: center;
      padding: 2rem;
    }
    .card {
      background: #1e293b; border: 1px solid #334155; border-radius: 12px;
      padding: 2.5rem; width: 100%; max-width: 700px;
      box-shadow: 0 8px 32px rgba(0,0,0,.4);
    }
    h1 { font-size: 1.75rem; margin-bottom: .25rem; color: #f8fafc; }
    .subtitle { color: #94a3b8; margin-bottom: 1.5rem; font-size: .95rem; }
    label { display: block; font-weight: 600; margin-bottom: .35rem; color: #cbd5e1; }
    input, textarea {
      width: 100%; padding: .65rem .85rem; border: 1px solid #475569;
      border-radius: 8px; background: #0f172a; color: #f1f5f9;
      font-family: inherit; font-size: .95rem; margin-bottom: 1.25rem;
    }
    textarea { min-height: 240px; resize: vertical; line-height: 1.5; }
    input:focus, textarea:focus {
      outline: none; border-color: #3b82f6;
      box-shadow: 0 0 0 3px rgba(59,130,246,.25);
    }
    button {
      background: #3b82f6; color: #fff; border: none; padding: .75rem 2rem;
      border-radius: 8px; font-size: 1rem; font-weight: 600; cursor: pointer;
      transition: background .2s;
    }
    button:hover { background: #2563eb; }
    #result {
      margin-top: 1.5rem; padding: 1rem; background: #0f172a;
      border: 1px solid #334155; border-radius: 8px; white-space: pre-wrap;
      font-family: 'Cascadia Code', 'Fira Code', monospace; font-size: .9rem;
      display: none; color: #a5f3fc; line-height: 1.5;
    }
    .tag { display: inline-block; background: #1e3a5f; color: #93c5fd; font-size: .7rem;
      padding: .15rem .5rem; border-radius: 9999px; margin-left: .5rem; vertical-align: middle; }
  </style>
</head>
<body>
  <div class="card">
    <h1>AI Resume Generator <span class="tag">MVP</span></h1>
    <p class="subtitle">Paste your resume and target role — get a polished version.</p>
    <form id="form">
      <label for="job_title">Target Job Title</label>
      <input id="job_title" name="job_title" placeholder="e.g. Senior Data Engineer" />
      <label for="resume_text">Resume Text</label>
      <textarea id="resume_text" name="resume_text"
        placeholder="Paste your current resume or work experience here..."></textarea>
      <button type="submit">Generate Improved Resume</button>
    </form>
    <div id="result"></div>
  </div>
  <script>
    document.getElementById('form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = e.target.querySelector('button');
      btn.textContent = 'Generating...';
      btn.disabled = true;
      try {
        const body = new URLSearchParams({
          resume_text: document.getElementById('resume_text').value,
          job_title: document.getElementById('job_title').value,
        });
        const res = await fetch('/generate', { method: 'POST', body, headers: {'Content-Type': 'application/x-www-form-urlencoded'} });
        const data = await res.json();
        const el = document.getElementById('result');
        el.style.display = 'block';
        el.textContent = data.improved_resume;
      } catch (err) {
        alert('Error: ' + err.message);
      } finally {
        btn.textContent = 'Generate Improved Resume';
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the resume input form."""
    return FORM_HTML


@app.post("/generate")
async def generate(
    resume_text: str = Form(...),
    job_title: str = Form(""),
):
    """Improve resume text. Tries OpenAI first (if key set), falls back to rules."""
    cleaned_resume = resume_text.strip()
    if not cleaned_resume:
        raise HTTPException(status_code=422, detail="resume_text must not be empty")

    job = job_title.strip() or None

    # Track the actual processing path; a configured key does not guarantee
    # that the external AI request succeeded.
    improved = llm_improve(cleaned_resume, job)
    if improved is not None:
        improved = improved.strip()
        if not improved:
            improved = None
    source = "ai" if improved is not None else "rules"

    if improved is None:
        improved = deterministic_improve(cleaned_resume, job)

    return JSONResponse({"improved_resume": improved, "source": source})
