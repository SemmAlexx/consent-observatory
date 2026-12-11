import argparse
from pathlib import Path
import uvicorn
from .app import create_app
from .config import Settings


def main():
    parser = argparse.ArgumentParser(description="Consent Observatory: controlled local browser audits")
    parser.add_argument("--port", type=int, default=8788)
    parser.add_argument("--data-dir", type=Path, default=Path(".auditpilot"))
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be between 1024 and 65535.")
    settings = Settings(port=args.port, data_dir=args.data_dir.resolve())
    uvicorn.run(create_app(settings), host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
