# HS Automation

Python automation for logging into university admission study portals (ApplyBoard, Crizac, and BPP). Includes a FastAPI HTTP server and a CLI for direct browser automation.

## Requirements

- Python 3.10+
- Google Chrome installed on your machine
- Portal credentials in a `.env` file (see Setup)

The app launches Chrome in **headless** mode by default (no visible window). Set `HEADLESS=false` in `.env` to debug with a visible browser.

## Setup

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in portal credentials:

```bash
cp .env.example .env
```

### Windows

Use the `py` launcher to create the virtual environment and install dependencies:

```cmd
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your credentials:

```cmd
copy .env.example .env
```

## Running the API

Start the HTTP API server from the project root (with your virtual environment activated):

**macOS / Linux:**

```bash
python -m src.api
```

**Windows:**

```cmd
py -m src.api
```

The server listens on `http://0.0.0.0:8000` by default. Override with `API_HOST` and `API_PORT` in `.env`.

- Health check: `GET http://localhost:8000/health`
- Interactive docs: `http://localhost:8000/docs`

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET/POST | `/applyboard/open-application/{app_id}` | Log in to ApplyBoard and open a 7-digit application |
| GET/POST | `/crizac/login` | Log in to Crizac |
| GET/POST | `/bpp/login` | Log in to BPP |
| GET/POST | `/bpp/record/{record_id}` | Log in to BPP and open a record (e.g. `P-0750935`) |

**Example — open an ApplyBoard application:**

```bash
curl -X POST http://localhost:8000/applyboard/open-application \
  -H "Content-Type: application/json" \
  -d '{"app_id": "5603417"}'
```

**Example — fetch a BPP record:**

```bash
curl http://localhost:8000/bpp/record/P-0750935
```

## CLI Usage

You can also run portal automation directly from the command line (ApplyBoard only):

**macOS / Linux:**

```bash
python -m src.main applyboard
python -m src.main applyboard --app-id 5603417
python -m src.main applyboard --headless --close
python -m src.main --list
```

**Windows:**

```cmd
py -m src.main applyboard
py -m src.main applyboard --app-id 5603417
py -m src.main applyboard --headless --close
py -m src.main --list
```

## Adding More Portals

1. Add credentials to `.env` and `.env.example`
2. Register the portal in `config/portals.yaml`
3. Create a new handler in `src/portals/` extending `BasePortal`
4. Wire it up in `src/service.py` and expose endpoints in `src/api.py`

## Project Structure

```
├── config/portals.yaml    # Portal metadata
├── src/
│   ├── api.py             # FastAPI HTTP server (python -m src.api)
│   ├── config.py          # Env and config loading
│   ├── main.py            # CLI entry point
│   ├── service.py         # Shared automation runner
│   └── portals/
│       ├── base.py        # Base portal interface
│       ├── applyboard.py  # ApplyBoard (Okta) login
│       ├── crizac.py      # Crizac login
│       └── bpp.py         # BPP login and record scraping
├── .env                   # Credentials (gitignored)
└── requirements.txt
```

## Troubleshooting

- If login fails, check `screenshots/` for debug captures.
- OAuth login URLs expire — grab a fresh link from ApplyBoard if the session URL stops working.
- The browser runs headless by default (`HEADLESS=true`). Set `HEADLESS=false` in `.env` if you want a visible Chrome window for debugging.
- Requires Google Chrome installed (`BROWSER_CHANNEL=chrome` in `.env`).
- On Windows, use `py` instead of `python` if `python` is not on your PATH. Both commands work once the virtual environment is activated.
