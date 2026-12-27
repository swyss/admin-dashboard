"""Backend entry point: `python -m app [--mode static|none]`.

Started by the control-center CLI (detached). Can also be run directly.
"""

from __future__ import annotations

import argparse
import logging
import sys

import uvicorn
from pydantic import ValidationError

from app.core.config import FrontendMode, Settings
from app.core.errors import DatastoreUnavailableError
from app.main import build_context, create_app, prepare

EXIT_CONFIG = 2
EXIT_DEPENDENCY = 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app", description="Modular Admin backend")
    parser.add_argument(
        "--mode", choices=[m.value for m in FrontendMode], help="frontend mode (default: FRONTEND_MODE)"
    )
    parser.add_argument("--host", help="bind address (default: HOST)")
    parser.add_argument("--port", type=int, help="port (default: PORT)")
    args = parser.parse_args(argv)

    overrides = {k: v for k, v in {"frontend_mode": args.mode, "host": args.host, "port": args.port}.items() if v}
    try:
        settings = Settings(**overrides)
    except (ValidationError, ValueError) as exc:
        print(f"Invalid configuration:\n{exc}", file=sys.stderr)
        return EXIT_CONFIG

    logging.basicConfig(level=settings.log_level.upper(), format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # one line per InfluxDB write is too noisy
    log = logging.getLogger("app")
    for user in (settings.admin, settings.viewer):
        if user.generated:
            log.warning("Generated development password for %r: %s", user.username, user.password)

    context = build_context(settings)
    try:
        prepare(context)  # fail fast with a readable message before the server starts
    except DatastoreUnavailableError as exc:
        log.error("%s", exc)
        context.database.close()
        return EXIT_DEPENDENCY
    app = create_app(settings, context)

    log.info("Listening on http://%s:%s (API docs: /api/docs)", settings.host, settings.port)
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level,
        proxy_headers=settings.is_production,
        server_header=False,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
