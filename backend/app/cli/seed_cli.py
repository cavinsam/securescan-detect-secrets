"""Command-line entry point for database seeding."""

from app.cli.seed import seed
from app.core.logging import get_logger

if __name__ == "__main__":
    seed()
    get_logger(__name__).info("seed_completed")
