#!/usr/bin/env python3
"""
Project Assessment Script

Standalone script for assessing a dbt project.
"""

import argparse
import logging
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.assessment.project_scanner import DbtProjectScanner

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
        description="Assess a dbt project for SQLMesh migration"
    )
    parser.add_argument(
        "project_path",
        type=Path,
        help="Path to the dbt project directory",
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
    print("dbt Project Assessment")
    print("=" * 80)
    print(f"\nProject: {project_path}\n")

    try:
        scanner = DbtProjectScanner(project_path)
        inventory = scanner.scan()

        # Print detailed inventory
        print("\nProject Name:", inventory.project_name)
        print("\nAsset Counts:")
        print("-" * 80)
        summary = inventory.summary()
        for key, value in summary["counts"].items():
            print(f"  {key.capitalize():15} {value:>5}")

        if inventory.materializations:
            print("\nMaterializations:")
            print("-" * 80)
            for mat_type, count in sorted(inventory.materializations.items()):
                print(f"  {mat_type:15} {count:>5}")

        if inventory.packages:
            print("\nPackages:")
            print("-" * 80)
            for package in sorted(inventory.packages):
                print(f"  • {package}")

        if inventory.sources:
            print("\nSources:")
            print("-" * 80)
            for source in sorted(inventory.sources):
                print(f"  • {source}")

        print("\n" + "=" * 80)
        print("Assessment complete")
        print("=" * 80 + "\n")

        return 0

    except Exception as e:
        logger.error(f"Assessment failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
