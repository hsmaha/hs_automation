# HS Automation

Python automation for logging into university admission study portals.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Google Chrome must be installed on your machine. The app launches Chrome in **headless** mode (no visible window) by default — no bundled Chromium needed.

Copy `.env.example` to `.env` and fill in portal credentials:

```bash
cp .env.example .env
```

Your ApplyBoard credentials are already configured in `.env` (this file is gitignored).

## Usage

Log in to ApplyBoard (opens a browser window and keeps the session open):

```bash
python -m src.main applyboard
```

Run headless and close after login:

```bash
python -m src.main applyboard --headless --close
```

List available portals:

```bash
python -m src.main --list
```

## Adding More Portals

1. Add credentials to `.env` and `.env.example`
2. Register the portal in `config/portals.yaml`
3. Create a new handler in `src/portals/` extending `BasePortal`
4. Register it in `src/main.py` under `PORTAL_REGISTRY`

## Project Structure

```
├── config/portals.yaml    # Portal metadata
├── src/
│   ├── config.py          # Env and config loading
│   ├── main.py            # CLI entry point
│   └── portals/
│       ├── base.py        # Base portal interface
│       └── applyboard.py  # ApplyBoard (Okta) login
├── .env                   # Credentials (gitignored)
└── requirements.txt
```

## Troubleshooting

- If login fails, check `screenshots/` for debug captures.
- OAuth login URLs expire — grab a fresh link from ApplyBoard if the session URL stops working.
- The browser runs headless by default (`HEADLESS=true`). Set `HEADLESS=false` in `.env` if you want a visible Chrome window for debugging.
- Requires Google Chrome installed (`BROWSER_CHANNEL=chrome` in `.env`).
