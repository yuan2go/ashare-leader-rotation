"""Command-line entry for the project-local Tushare capability probe."""

from alpha_lake.probe import MAX_REQUESTS, main

__all__ = ["MAX_REQUESTS", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
