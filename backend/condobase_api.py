from __future__ import annotations

import os

import uvicorn

from app.main import app


def main() -> None:
    host = os.getenv("CONDOBASE_API_HOST", "127.0.0.1")
    port = int(os.getenv("CONDOBASE_API_PORT", "8000"))
    log_level = os.getenv("LOG_LEVEL", "info").lower()
    uvicorn.run(app, host=host, port=port, log_level=log_level, reload=False)


if __name__ == "__main__":
    main()
