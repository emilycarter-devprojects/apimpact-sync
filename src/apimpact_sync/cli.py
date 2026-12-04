"""Command-line management for the APImpact sync service."""

import argparse
import json

from . import __version__, install, status, stop


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="apimpact-sync",
        description="Manage the APImpact sync service.",
    )
    parser.add_argument("--version", action="version",
                        version="apimpact-sync %s" % __version__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("install", help="Download the worker and install the service.")
    sub.add_parser("start", help="Start the service.")
    sub.add_parser("stop", help="Stop the service.")
    sub.add_parser("status", help="Show service status.")

    args = parser.parse_args(argv)
    if args.command in ("install", "start"):
        ok = install()
        print("service installed" if ok else "service not installed")
        return 0 if ok else 1
    if args.command == "stop":
        print("service stopped" if stop() else "service not running")
        return 0
    if args.command == "status":
        print(json.dumps(status(), indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
