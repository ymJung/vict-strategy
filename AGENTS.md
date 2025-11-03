# Repository Guidelines

## Project Structure & Module Organization
Place all executable code in `src/`, mirroring the modules described in `task.md`: `src/core` for environment and startup checks, `src/kiwoom` for OpenAPI+ wrappers, `src/analysis` for lead-stock scoring, `src/realtime` for minute-bar aggregation, `src/notifier` for Telegram delivery, and `src/logger` for persistence. Keep shared settings in `src/settings.py` so every layer loads configuration from `.env`. Store tests in `tests/` with the same package layout (`tests/analysis/test_scoring.py`, etc.). Non-code artefacts such as `spec.md`, `task.md`, and `python-dot.env` stay in the repository root for quick reference.

## Build, Test, and Development Commands
Create a 32-bit virtual environment before installing dependencies: `py -3 -m venv .venv && .venv\Scripts\activate`. Install requirements with `pip install -r requirements.txt`. Use `python -m pytest` for the test suite and `python -m src.entrypoint` (or equivalent) to run the scheduler that ties analysis, realtime monitoring, and notifications together. When iterating on the Kiwoom client, `python -m src.kiwoom.debug_fetch --tr 0186` is a convenient pattern for manual checks.

## Coding Style & Naming Conventions
Follow PEP 8 with 4-space indentation. Module and package names stay lowercase with underscores (`lead_score.py`), while classes use PascalCase (`RealtimeMonitor`). Configuration keys in `.env` should remain uppercase snake case (`TELEGRAM_BOT_TOKEN_A`). Run `ruff check .` and `black src tests` before opening a pull request; add both tools to `requirements-dev.txt` if missing.

## Testing Guidelines
Use `pytest` with descriptive function names such as `test_rank_filters_negative_returns`. Group fixtures for Kiwoom stubs under `tests/conftest.py`. Maintain regression CSVs in `tests/fixtures/` to replay TR responses, and target the scenarios listed in `task.md` (scoring, theme weighting, realtime thresholds). Aim for >=80% coverage on `src/analysis` and `src/realtime`, verified with `pytest --cov=src/analysis --cov=src/realtime`.

## Commit & Pull Request Guidelines
The repository is pre-initialization, so adopt Conventional Commits (`feat: add realtime monitor loop`). Keep commits focused on one module, referencing requirements like `CORE-002` or `LSC-001` from `task.md` when relevant. Pull requests should describe motivation, major changes, test evidence (`pytest` output or screenshots for Telegram formatting), and any configuration updates (`.env`, `requirements.txt`). Tag reviewers who own adjacent modules to surface cross-cutting changes early.

## Environment & Secrets
Copy `python-dot.env` to `.env` locally and populate the tokens, weightings, and thresholds noted in `task.md`. Never commit real credentials; instead, document placeholder values in PRs. When sharing runtime issues, redact bot tokens and account numbers in logs before attaching them to issues or discussions.
