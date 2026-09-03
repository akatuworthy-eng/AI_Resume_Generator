# AI Resume Generator

A minimal FastAPI application that takes your resume text and a target job title, then produces a cleaned, polished version. Works out of the box with a built-in rule-based summarizer; optionally calls OpenAI for AI-powered improvements.

## Features

- **Instant mode (no API key required)** — normalizes section headers, collapses whitespace, removes duplicate lines, and optionally prepends a target-role header.
- **AI mode (optional)** — when `OPENAI_API_KEY` is set, sends your resume to GPT-4o-mini for professional rewriting. Falls back to rules on any error.
- Clean, dark-themed single-page UI.
- Fully typed Python backend with Pydantic request handling via FastAPI Forms.

## Quick Start

```bash
# Clone
git clone https://github.com/akatuworthy-eng/AI_Resume_Generator.git
cd AI_Resume_Generator

# Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload
```

Open **http://localhost:8000** in your browser.

## Endpoints

| Method | Path       | Description                              |
|--------|------------|------------------------------------------|
| GET    | `/`        | HTML form — paste resume and job title   |
| POST   | `/generate`| Returns improved resume JSON             |

### POST /generate

**Request** (`application/x-www-form-urlencoded`):

| Field       | Required | Description                    |
|-------------|----------|--------------------------------|
| `resume_text` | Yes    | Raw resume or experience text  |
| `job_title`   | No     | Target job title for tailoring |

**Response**:

```json
{
  "improved_resume": "...",
  "source": "ai" | "rules"
}
```

## Adding AI Mode

Set your OpenAI API key as an environment variable:

```bash
export OPENAI_API_KEY="sk-..."
```

If the key is missing or the API call fails, the app automatically falls back to the deterministic rule-based processor. **Never commit your API key to version control.**

## Running Tests

```bash
pip install pytest
pytest tests/
```

## Project Structure

```
.
├── main.py              # FastAPI application
├── requirements.txt     # Python dependencies
├── tests/
│   └── test_app.py      # API tests
├── .gitignore
└── README.md
```

## License

MIT
