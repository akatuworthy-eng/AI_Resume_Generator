"""Tests for the AI Resume Generator API."""

import os

# Ensure no API key is set so we exercise the fallback path
os.environ.pop("OPENAI_API_KEY", None)

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_index_returns_html():
    """GET / returns an HTML form page."""
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Resume" in resp.text


def test_generate_without_api_key():
    """POST /generate works with no API key — exercises the rule-based fallback."""
    payload = {
        "resume_text": (
            "JOHN DOE\n\n"
            "EXPERIENCE\n\n"
            "Software Engineer  |  Acme Corp  |  2020 - 2023\n"
            "Built  microservices  using  Python  and  FastAPI.\n"
            "Built  microservices  using  Python  and  FastAPI.\n\n\n"
            "EDUCATION\n\n"
            "BS Computer Science  —  State University\n"
        ),
        "job_title": "Backend Engineer",
    }
    resp = client.post("/generate", data=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert "improved_resume" in body
    assert "source" in body
    improved = body["improved_resume"]
    # Double spaces should be collapsed
    assert "  " not in improved
    # Target role should be present
    assert "Backend Engineer" in improved
    # Duplicate line removed
    assert improved.count("Built microservices") == 1


def test_generate_empty_title():
    """POST /generate with empty job_title still works."""
    resp = client.post("/generate", data={"resume_text": "Hello world", "job_title": ""})
    assert resp.status_code == 200
    assert "Hello world" in resp.json()["improved_resume"]


def test_section_header_normalization():
    """ALL-CAPS section headers are normalized."""
    text = "EXPERIENCE\nLed team of 5.\n\nEDUCATION\nBS CS."
    resp = client.post("/generate", data={"resume_text": text, "job_title": ""})
    improved = resp.json()["improved_resume"]
    assert "Experience" in improved
    assert "Education" in improved


def test_generate_rejects_blank_resume():
    """Whitespace-only resume input is rejected instead of returning an empty result."""
    resp = client.post("/generate", data={"resume_text": "   \n  ", "job_title": ""})
    assert resp.status_code == 422


def test_generate_reports_rules_when_ai_falls_back(monkeypatch):
    """A configured API key must not make a rules-based result look AI-generated."""
    import main

    monkeypatch.setenv("OPENAI_API_KEY", "configured-for-test")
    monkeypatch.setattr(main, "llm_improve", lambda text, job_title=None: None)

    resp = client.post(
        "/generate",
        data={"resume_text": "Experience\nBuilt APIs.", "job_title": ""},
    )

    assert resp.status_code == 200
    assert resp.json()["source"] == "rules"



def test_generate_falls_back_when_ai_returns_blank(monkeypatch):
    """An empty AI completion must not be reported as a successful AI result."""
    import main

    monkeypatch.setenv("OPENAI_API_KEY", "configured-for-test")
    monkeypatch.setattr(main, "llm_improve", lambda text, job_title=None: "  \n ")

    resp = client.post(
        "/generate",
        data={"resume_text": "Experience\nBuilt APIs.", "job_title": ""},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "rules"
    assert "Built APIs." in body["improved_resume"]
