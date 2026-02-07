#!/usr/bin/env python3
"""
Main Migration Script

Orchestrates the complete dbt to SQLMesh migration workflow.
"""

import argparse
import logging
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.assessment.project_scanner import DbtProjectScanner
from src.conversion.full_converter import FullConverter
from src.discovery.model_mapper import ModelMapper
from src.initialization.sqlmesh_init import SqlmeshInitializer
from src.translation.macro_translator import MacroTranslator
from src.validation.migration_validator import MigrationValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def setup_argparse() -> argparse.ArgumentParser:
    """Setup command-line argument parser.

    Returns:
        Configured ArgumentParser
    """
    parser = argparse.ArgumentParser(
        description="Migrate a dbt project to SQLMesh",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run complete migration
  python run_migration.py /path/to/dbt/project

  # Run with specific engine
  python run_migration.py /path/to/dbt/project --engine duckdb

  # Skip conversion step
  python run_migration.py /path/to/dbt/project --skip-conversion

  # Enable verbose logging
  python run_migration.py /path/to/dbt/project --verbose
        """,
    )

    parser.add_argument(
        "project_path",
        type=Path,
        help="Path to the dbt project directory",
    )

    parser.add_argument(
        "--engine",
        type=str,
        default=None,
        help="Database engine type (e.g., duckdb, snowflake)",
    )

    parser.add_argument(
        "--skip-conversion",
        action="store_true",
        help="Skip the optional full conversion step",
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

    return parser


def print_step_header(step_number: int, step_name: str) -> None:
    """Print a formatted step header.

    Args:
        step_number: Step number
        step_name: Name of the step
    """
    print("\n" + "=" * 80)
    print(f"Step {step_number}: {step_name}")
    print("=" * 80 + "\n")


def run_assessment(project_path: Path) -> bool:
    """Run project assessment step.

    Args:
        project_path: Path to the dbt project

    Returns:
        True if assessment succeeded
    """
    print_step_header(1, "Project Assessment")

    try:
        scanner = DbtProjectScanner(project_path)
        inventory = scanner.scan()

        print("\nProject Inventory:")
        print("-" * 80)
        summary = inventory.summary()
        for key, value in summary["counts"].items():
            print(f"  {key.capitalize()}: {value}")

        if summary["materializations"]:
            print("\nMaterializations:")
            for mat_type, count in summary["materializations"].items():
                print(f"  {mat_type}: {count}")

        return True

    except Exception as e:
        logger.error(f"Assessment failed: {e}")
        return False


def run_initialization(project_path: Path, engine_type: str = None) -> bool:
    """Run SQLMesh initialization step.

    Args:
        project_path: Path to the dbt project
        engine_type: Optional engine type

    Returns:
        True if initialization succeeded
    """
    print_step_header(2, "SQLMesh Initialization")

    try:
        initializer = SqlmeshInitializer()
        initializer.initialize(project_path, engine_type=engine_type)

        print("\n✓ SQLMesh initialized successfully")
        print(f"  Created: {project_path / 'sqlmesh.yaml'}")

        return True

    except ValueError as e:
        logger.warning(f"Initialization skipped: {e}")
        return True  # Already initialized is OK

    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        return False


def run_discovery(project_path: Path) -> bool:
    """Run model discovery and mapping step.

    Args:
        project_path: Path to the dbt project

    Returns:
        True if discovery succeeded
    """
    print_step_header(3, "Model Discovery and Mapping")

    try:
        mapper = ModelMapper()
        mapper.print_mapping_table()

        mapping_info = mapper.map_models(project_path)

        if mapping_info["model_counts"]:
            print("\nModel Counts by Kind:")
            print("-" * 80)
            for kind, count in mapping_info["model_counts"].items():
                print(f"  {kind}: {count}")

        return True

    except Exception as e:
        logger.error(f"Discovery failed: {e}")
        return False


def run_translation(project_path: Path) -> bool:
    """Run macro translation analysis step.

    Args:
        project_path: Path to the dbt project

    Returns:
        True if translation analysis succeeded
    """
    print_step_header(4, "Macro and Jinja Translation")

    try:
        translator = MacroTranslator()
        report = translator.analyze_macros(project_path)

        print(f"\nTotal Macros: {report.total_macros}")
        print(f"  Built-in: {len(report.builtin_macros)}")
        print(f"  Custom: {len(report.custom_macros)}")
        print(f"  Supported: {len(report.supported_builtins)}")
        print(f"  Needs Review: {len(report.needs_review)}")

        if report.supported_builtins:
            print("\nSupported Built-in Macros:")
            for macro in sorted(report.supported_builtins)[:5]:
                print(f"  ✓ {macro}")
            if len(report.supported_builtins) > 5:
                print(f"  ... and {len(report.supported_builtins) - 5} more")

        if report.needs_review:
            print("\nMacros Needing Review:")
            for macro in sorted(report.needs_review)[:5]:
                print(f"  ⚠ {macro}")
            if len(report.needs_review) > 5:
                print(f"  ... and {len(report.needs_review) - 5} more")

        return True

    except Exception as e:
        logger.error(f"Translation analysis failed: {e}")
        return False


def run_validation(project_path: Path, run_tests: bool = True) -> bool:
    """Run migration validation step.

    Args:
        project_path: Path to the dbt project
        run_tests: Whether to run tests

    Returns:
        True if validation succeeded
    """
    print_step_header(5, "Validation and Testing")

    try:
        validator = MigrationValidator()
        report = validator.validate(project_path, run_tests=run_tests)

        print(f"\nValidation Results:")
        print("-" * 80)
        print(f"  Models Loaded: {report.model_count}")
        print(f"  Plan Created: {'✓' if report.plan_created else '✗'}")

        if run_tests:
            print(f"  Tests Passed: {'✓' if report.tests_passed else '✗'}")
            if report.test_count > 0:
                print(f"  Total Tests: {report.test_count}")

        if report.warnings:
            print("\nWarnings:")
            for warning in report.warnings:
                print(f"  ⚠ {warning}")

        if report.errors:
            print("\nErrors:")
            for error in report.errors:
                print(f"  ✗ {error}")

        return report.success

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        return False


def run_conversion(project_path: Path) -> bool:
    """Run optional full conversion step.

    Args:
        project_path: Path to the dbt project

    Returns:
        True if conversion succeeded
    """
    print_step_header(6, "Optional Full Conversion")

    try:
        converter = FullConverter()
        report = converter.convert(project_path)

        print(f"\nConversion Results:")
        print("-" * 80)
        print(f"  Models Converted: {report.models_converted}")

        if report.output_path:
            print(f"  Output Path: {report.output_path}")

        if report.warnings:
            print("\nWarnings:")
            for warning in report.warnings:
                print(f"  ⚠ {warning}")

        if report.errors:
            print("\nErrors:")
            for error in report.errors:
                print(f"  ✗ {error}")

        return report.success

    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        return False


def main() -> int:
    """Main entry point.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    parser = setup_argparse()
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    project_path = args.project_path.resolve()

    print("\n" + "=" * 80)
    print("dbt to SQLMesh Migration Workflow")
    print("=" * 80)
    print(f"\nProject: {project_path}")
    if args.engine:
        print(f"Engine: {args.engine}")
    print()

    # Execute workflow steps
    steps = [
        ("Assessment", lambda: run_assessment(project_path)),
        ("Initialization", lambda: run_initialization(project_path, args.engine)),
        ("Discovery", lambda: run_discovery(project_path)),
        ("Translation", lambda: run_translation(project_path)),
        ("Validation", lambda: run_validation(project_path, not args.skip_tests)),
    ]

    if not args.skip_conversion:
        steps.append(("Conversion", lambda: run_conversion(project_path)))

    results = {}
    for step_name, step_func in steps:
        success = step_func()
        results[step_name] = success

        if not success and step_name in ["Assessment", "Initialization", "Validation"]:
            print(f"\n✗ Critical step '{step_name}' failed. Stopping workflow.")
            return 1

    # Print summary
    print("\n" + "=" * 80)
    print("Migration Summary")
    print("=" * 80 + "\n")

    for step_name, success in results.items():
        status = "✓" if success else "✗"
        print(f"  {status} {step_name}")

    all_success = all(results.values())

    if all_success:
        print("\n✓ Migration workflow completed successfully!")
        print("\nNext steps:")
        print("  1. Review the generated sqlmesh.yaml configuration")
        print("  2. Update profiles.yml with connection details if needed")
        print("  3. Run: sqlmesh plan")
        print("  4. Run: sqlmesh apply")
        return 0
    else:
        print("\n✗ Migration workflow completed with errors.")
        print("  Review the errors above and address them before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
