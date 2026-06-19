"""CLI entry point for portal login automation."""

from __future__ import annotations

import argparse
import json
import os
import sys

from src.portals import LoginResult
from src.service import run_applyboard, run_into, run_murdoch

PORTAL_REGISTRY = {"applyboard": "applyboard", "into": "into", "murdoch": "murdoch"}


def print_result(result: LoginResult) -> None:
    status = "SUCCESS" if result.success else "FAILED"
    print(f"\n[{status}] {result.portal}")
    print(f"  Message: {result.message}")
    if result.app_id:
        print(f"  App ID: {result.app_id}")
    if result.final_url:
        print(f"  URL: {result.final_url}")
    if result.opened_urls:
        print("  Opened application tabs:")
        for index, url in enumerate(result.opened_urls, start=1):
            print(f"    {index}. {url}")
    if result.requirements:
        print("  Requirements:")
        print(json.dumps(result.requirements, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Log in to university admission study portals."
    )
    parser.add_argument(
        "portal",
        nargs="?",
        default="applyboard",
        choices=sorted(PORTAL_REGISTRY.keys()),
        help="Portal to log in to (default: applyboard)",
    )
    parser.add_argument(
        "--app-id",
        help="Open a specific 7-digit application ID (e.g. 5603417)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser without a visible window (overrides .env HEADLESS)",
    )
    parser.add_argument(
        "--close",
        action="store_true",
        help="Close browser immediately after login attempt",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available portals and exit",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list:
        print("Available portals:")
        for key in sorted(PORTAL_REGISTRY):
            print(f"  - {key}")
        return 0

    if args.headless:
        os.environ["HEADLESS"] = "true"

    try:
        if args.portal == "applyboard":
            result = run_applyboard(
                app_id=args.app_id,
                keep_open=not args.close,
            )
        elif args.portal == "into":
            result = run_into(keep_open=not args.close)
        elif args.portal == "murdoch":
            result = run_murdoch(keep_open=not args.close)
        else:
            print(f"Error: Portal '{args.portal}' is not supported.", file=sys.stderr)
            return 1

        print_result(result)
        return 0 if result.success else 1
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
