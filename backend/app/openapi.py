"""Exports the OpenAPI schema without starting a server: `python -m app.openapi [path]`.

No data store is contacted: the clients connect lazily and the app is not started.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from app.core.config import FrontendMode, Settings
from app.main import build_context, create_app
from app.services.home.demo import DemoProvider

_UNUSED = "127.0.0.1:9"  # discard port, never contacted


def schema() -> dict[str, object]:
    settings = Settings(
        frontend_mode=FrontendMode.NONE,
        admin_password="x" * 12,
        viewer_password="y" * 12,
        database_url=f"postgresql://openapi:openapi@{_UNUSED}/openapi",
        redis_url=f"redis://{_UNUSED}/0",
        influx_url=f"http://{_UNUSED}",
        influx_token="openapi",  # noqa: S106 - placeholder, never sent
        _env_file=None,
    )
    ctx = build_context(settings, provider=DemoProvider("UTC", "-"))
    return create_app(settings, ctx, start_simulator=False).openapi()


def main() -> None:
    text = json.dumps(schema(), indent=2, ensure_ascii=False) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
