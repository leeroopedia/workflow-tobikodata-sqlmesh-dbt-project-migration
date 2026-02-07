#!/usr/bin/env python3
"""
Migration Validation Script

Standalone script for validating a dbt to SQLMesh migration.
"""

import argparse
import logging
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.validation.migration_validator import MigrationValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    parser = argparse.ArgumentParser(
        description="Validate dbt to SQLMesh migration"
    )
    parser.add_argument(
        "project_path",
        type=Path,
        help="Path to the dbt project directory",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip running tests during validation",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    project_path = args.project_path.resolve()

    print("\n" + "=" * 80)
    print("Migration Validation")
    print("=" * 80)
    print(f"\nProject: {project_path}\n")

    try:
        validator = MigrationValidator()
        report = validator.validate(project_path, run_tests=not args.skip_tests)

        validator.print_validation_report(report)

        if report.success:
            print("\n✓ Validation passed! The migration is ready.")
            return 0
        else:
            print("\n✗ Validation failed. Please address the errors above.")
            return 1

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
