# Contributing to CyberMap AI

Thanks for your interest! The project is intentionally small and
dependency-free - please keep it that way.

## Dev setup

```bash
git clone https://github.com/AbduF/CyberMap-AI.git
cd CyberMap-AI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest
python3 app.py          # http://localhost:8000
```

Full setup and troubleshooting: SETUP.md.

## Ground rules

- **Frontend:** vanilla ES2020 + canvas only - no JS frameworks, no map/chart libraries.
- **Backend:** Python 3.9+, Flask 3; new dependencies need a strong justification.
- **Tests:** `python -m pytest tests/ -q` must pass (12 tests) before any push; CI enforces it.
- **Assets:** when you edit CSS/JS, bump the `?v=1.0.x` version strings in
  `templates/index.html` so browsers pick up the new files.
- **Secrets:** never commit a real `.env` - only `.env.example` is tracked.
- **Honesty states:** keep the SIMULATED FEED badge and data-mode labels - the UI
  never fakes a "live" claim.

## Workflow

1. Create a feature branch, commit small and focused.
2. Open a PR against `main`; the CI check must be green.
3. Everyday update flow and Pi deployment steps: docs/GITHUB_UPLOAD_STEPS.md.

For security-sensitive reports, see SECURITY.md first.
