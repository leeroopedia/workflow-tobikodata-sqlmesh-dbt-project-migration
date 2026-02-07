"""
Migration Validator

Validates dbt to SQLMesh migration using plan and test operations.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ValidationReport:
    """Report on migration validation results."""

    success: bool = False
    plan_created: bool = False
    tests_passed: bool = False
    model_count: int = 0
    test_count: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    details: Dict[str, any] = field(default_factory=dict)

    def summary(self) -> Dict[str, any]:
        """Generate a summary dictionary.

        Returns:
            Dictionary with validation summary
        """
        return {
            "success": self.success,
            "plan_created": self.plan_created,
            "tests_passed": self.tests_passed,
            "model_count": self.model_count,
            "test_count": self.test_count,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
            "details": self.details,
        }


class MigrationValidator:
    """Validates dbt to SQLMesh migration."""

    def __init__(self):
        """Initialize the migration validator."""
        pass

    def validate(self, project_path: Path, run_tests: bool = True) -> ValidationReport:
        """Validate the migration using SQLMesh plan and test.

        Args:
            project_path: Path to the dbt project
            run_tests: Whether to run tests (default True)

        Returns:
            ValidationReport with validation results
        """
        project_path = Path(project_path)
        logger.info(f"Validating migration for project at {project_path}")

        report = ValidationReport()

        # Check for SQLMesh configuration
        sqlmesh_config = project_path / "sqlmesh.yaml"
        if not sqlmesh_config.exists():
            report.errors.append(
                "SQLMesh not initialized. Run initialization step first."
            )
            return report

        try:
            # Import SQLMesh
            from sqlmesh import Context

            # Create context
            context = Context(paths=project_path)

            # Validate models loaded
            model_count = len(context.models)
            report.model_count = model_count
            logger.info(f"Loaded {model_count} models")

            if model_count == 0:
                report.warnings.append("No models found in project")

            # Create a plan (dry run)
            report.plan_created = self._create_plan(context, report)

            # Run tests if requested
            if run_tests:
                report.tests_passed = self._run_tests(context, report)

            # Determine overall success
            report.success = (
                report.plan_created
                and (report.tests_passed or not run_tests)
                and len(report.errors) == 0
            )

            logger.info(f"Validation complete: Success={report.success}")

        except ImportError:
            error_msg = "SQLMesh not installed. Install with: pip install sqlmesh"
            logger.error(error_msg)
            report.errors.append(error_msg)

        except Exception as e:
            error_msg = f"Validation failed: {str(e)}"
            logger.error(error_msg)
            report.errors.append(error_msg)

        return report

    def _create_plan(self, context, report: ValidationReport) -> bool:
        """Create a SQLMesh plan (dry run).

        Args:
            context: SQLMesh context
            report: ValidationReport to update

        Returns:
            True if plan created successfully
        """
        try:
            logger.info("Creating SQLMesh plan (dry run)")

            # Create plan without applying
            plan = context.plan(
                auto_apply=False,
                no_prompts=True,
                skip_tests=True,
            )

            report.details["plan"] = {
                "start": str(plan.start) if plan else None,
                "end": str(plan.end) if plan else None,
                "missing_intervals": len(plan.missing_intervals) if plan else 0,
            }

            logger.info("Plan created successfully")
            return True

        except Exception as e:
            error_msg = f"Failed to create plan: {str(e)}"
            logger.error(error_msg)
            report.errors.append(error_msg)
            return False

    def _run_tests(self, context, report: ValidationReport) -> bool:
        """Run SQLMesh tests.

        Args:
            context: SQLMesh context
            report: ValidationReport to update

        Returns:
            True if all tests passed
        """
        try:
            logger.info("Running SQLMesh tests")

            # Get test results
            test_results = context.test()

            # Count tests
            total_tests = len(test_results.successes) + len(test_results.failures)
            report.test_count = total_tests

            report.details["tests"] = {
                "total": total_tests,
                "passed": len(test_results.successes),
                "failed": len(test_results.failures),
            }

            if test_results.failures:
                for failure in test_results.failures:
                    report.errors.append(f"Test failed: {failure}")

                logger.warning(f"{len(test_results.failures)} test(s) failed")
                return False

            logger.info(f"All {total_tests} tests passed")
            return True

        except Exception as e:
            error_msg = f"Failed to run tests: {str(e)}"
            logger.error(error_msg)
            report.errors.append(error_msg)
            return False

    def print_validation_report(self, report: ValidationReport) -> None:
        """Print a formatted validation report.

        Args:
            report: ValidationReport to print
        """
        print("\nValidation Report")
        print("=" * 80)

        if report.success:
            print("\n✓ Migration validation PASSED")
        else:
            print("\n✗ Migration validation FAILED")

        print(f"\nModels Loaded: {report.model_count}")
        print(f"Plan Created: {'Yes' if report.plan_created else 'No'}")

        if report.test_count > 0:
            print(f"Tests Run: {report.test_count}")
            print(f"Tests Passed: {'Yes' if report.tests_passed else 'No'}")

        if report.warnings:
            print("\n\nWarnings:")
            print("-" * 80)
            for warning in report.warnings:
                print(f"  ⚠ {warning}")

        if report.errors:
            print("\n\nErrors:")
            print("-" * 80)
            for error in report.errors:
                print(f"  ✗ {error}")

        if report.details:
            print("\n\nDetails:")
            print("-" * 80)
            for key, value in report.details.items():
                print(f"  {key}: {value}")

        print("\n" + "=" * 80)
