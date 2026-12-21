# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Anna Dialer / AI Booker Control Center": an internal Flask web portal for Achieve Test Prep that monitors and controls an AI voice dialer. The dialer is built on ElevenLabs conversational agents, and leads come from Salesforce. `reference.md` holds the planned feature map: dialer start/stop/status, conversation search, stats with a CSV export, a manual test zone, settings and user admin. Most portal pages beyond the dashboard and login are still stubs.

## Commands

The project uses Pipenv with an in-project `.venv`. Python must be 3.14 or later.

```bash
pipenv install                                   # install deps into .venv
.venv/bin/python application.py                  # run dev server on :5000 (debug)
.venv/bin/flask --app application:app run        # alternative; also what .vscode/launch.json uses
.venv/bin/python -m unittest discover -s tests -v                       # all tests
.venv/bin/python -m unittest tests.test_auth.AuthFlowTest.test_is_allowed_email -v  # single test
.venv/bin/mypy .                                 # type checking (mypy is the only linter configured)
.venv/bin/python -m service.aibooker             # run the gRPC backend service (unix socket)
.venv/bin/python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. service/aibooker.proto  # regenerate stubs
```

The app imports `MySQLdb` (the `mysqlclient` package), but `mysqlclient` is **not** listed in `Pipfile`. It is installed in `.venv` by hand. Importing the app needs it even when running tests.

## Architecture

**Entry point: `application.py`.** It calls `load_dotenv()` *before* importing the app modules, because `api/sys_config.py` and `portal/auth.py` read the environment and the DB when they are imported. Keep that order. The module creates the global `app`, registers both blueprints and calls `create_app()` at import time. `create_app()` sets up the secret key and OAuth, then runs `Base.metadata.create_all(engine)`, so importing `application` connects to the database.

**Jinja delimiters are changed to `[[ ... ]]`** so that `{{ ... }}` reaches Vue untouched. In templates, use `[[ var ]]` for Jinja output and `{{ var }}` for Vue. `{% ... %}` blocks still work as normal Jinja.

**Two blueprints:**
- `portal/` (`portal_bp`, no prefix) serves server-rendered pages. Each page extends `portal/templates/container.html`, which holds the nav and loads Pure.css, Font Awesome and Vue 3 from CDNs. A page's Vue app lives in a `<template id="...-template">` inside `{% block script %}` and mounts from an ES module in `static/js/views/`. Shared JS helpers are in `static/js/components/`: `fetchInfo` in `apiService.js`, Chart.js wrappers in `drawGraph.js`, and `notify.js`.
- `api/` (`api_bp`, prefix `/api/v1`) serves the JSON endpoints that the Vue pages call. Its `before_request` returns 403 unless the request hostname is in the comma-separated `ALLOWED_HOSTS` env var. The app also creates a Flask-Limiter at import time with defaults of 200/day and 50/hour.

**Auth.** Every endpoint requires login, enforced by a global `app.before_request` in `application.py`. Its allowlist covers `portal.login`, `portal.google_login`, `portal.google_callback` and `static`. A new public endpoint must be added there. Login uses Google OIDC through Authlib (`portal/auth.py`). Only verified emails whose domain appears in the DB setting `LOGIN_DOMAINS` (comma-separated) are let in. That setting is read **once, at import time**, into `ALLOWED_LOGIN_DOMAINS` / `ALLOWED_EMAIL_DOMAINS`. `security.py` defines the SQLAlchemy `User` model and Flask-Login user lookups (`get_or_create_user` and others).

**Two DB access styles share one MySQL database.** Both are configured by `DB_CONFIG` in `api/sys_config.py`, from the `STATS_HOST`, `STATS_USER`, `STATS_PWD` and `STATS_DB` env vars.
- `security.py` uses the SQLAlchemy ORM (`engine`, `SessionLocal`), and only for `users`.
- `api/db.py` and `api/settings.py` use raw `MySQLdb` connections. `get_setting(key)` reads the `settings` key/value table with a 30-second in-process cache, and `set_setting` writes JSON-encoded dicts. Runtime configuration, such as `LOGIN_DOMAINS` and the ElevenLabs agent config under `AGENTS`, lives in this table, not in env vars.
- `db/Users.sql` holds the DDL for `users` and `user_roles`. Roles are not used in code yet.

**External integrations:**
- `api/elevenlabs_connector.py` lists ElevenLabs agents, using an API key taken from the `AGENTS` setting.
- `api/svc_connector.py` is a gRPC client that talks to `service/aibooker.py` (the dialer backend) over the unix socket `/tmp/aibooker_service.sock`. The contract is `service/aibooker.proto`, and `aibooker_pb2*.py` are generated files. This path is a work in progress and currently broken: the client has a typo (`insecure_channel`), and the server sets a `message` field that does not exist in `StatusReply`.
- `api/base_request.py` is a thin `requests` wrapper.

**Logging** goes to stdout and to the rotating file `log/app.log`, at DEBUG level. The `log/` directory must exist.

## Tests

`tests/test_auth.py` uses `unittest` and Flask's test client. To keep the auth stack off MySQL, it swaps `security.engine` / `security.SessionLocal` (and `application.engine`) for in-memory SQLite and sets `portal.auth.ALLOWED_EMAIL_DOMAINS` directly. Google OAuth is mocked with `patch.object(portal.auth.oauth.google, ...)`. A real (or at least reachable) MySQL setup is still touched when `application` is imported, because `create_app()` runs at import. New tests should follow the same pattern of patching module attributes.

## Configuration

`.env` is gitignored and loaded by python-dotenv. Variables the code reads today: `FLASK_SECRET_KEY`, `ALLOWED_HOSTS`, `STATS_*`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` (optional), `SERVICE_URL` and `FLASK_DEBUG`. `.env` also defines Salesforce (`SF_*`), booking (`BOOK_*`), ElevenLabs, webhook and telemetry variables that belong to the dialer service rather than to this portal.
