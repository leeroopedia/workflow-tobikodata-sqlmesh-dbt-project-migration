"""
Macro Translator

Analyzes dbt Jinja macros and reports on SQLMesh compatibility.
"""

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Set

logger = logging.getLogger(__name__)


@dataclass
class MacroCompatibilityReport:
    """Report on macro compatibility with SQLMesh."""

    total_macros: int = 0
    builtin_macros: List[str] = field(default_factory=list)
    custom_macros: List[str] = field(default_factory=list)
    supported_builtins: List[str] = field(default_factory=list)
    needs_review: List[str] = field(default_factory=list)
    compatibility_notes: Dict[str, str] = field(default_factory=dict)

    def summary(self) -> Dict[str, any]:
        """Generate a summary dictionary.

        Returns:
            Dictionary with compatibility summary
        """
        return {
            "total_macros": self.total_macros,
            "builtin_count": len(self.builtin_macros),
            "custom_count": len(self.custom_macros),
            "supported_builtin_count": len(self.supported_builtins),
            "needs_review_count": len(self.needs_review),
            "builtin_macros": self.builtin_macros,
            "custom_macros": self.custom_macros,
            "supported_builtins": self.supported_builtins,
            "needs_review": self.needs_review,
            "compatibility_notes": self.compatibility_notes,
        }


class MacroTranslator:
    """Analyzes and translates dbt Jinja macros for SQLMesh compatibility."""

    # dbt built-in macros that are supported by SQLMesh
    SUPPORTED_BUILTINS = {
        "ref",
        "source",
        "config",
        "is_incremental",
        "var",
        "this",
        "target",
        "env_var",
        "execute",
        "exceptions",
        "log",
        "run_started_at",
        "invocation_id",
        "modules",
        "flags",
    }

    # Common dbt utility macros
    COMMON_UTILITIES = {
        "dbt_utils.star",
        "dbt_utils.union_relations",
        "dbt_utils.get_column_values",
        "dbt_utils.pivot",
        "dbt_utils.surrogate_key",
        "dbt_utils.safe_cast",
        "dbt_utils.date_spine",
    }

    def __init__(self):
        """Initialize the macro translator."""
        pass

    def analyze_macros(self, project_path: Path) -> MacroCompatibilityReport:
        """Analyze macros in the dbt project for SQLMesh compatibility.

        Args:
            project_path: Path to the dbt project

        Returns:
            MacroCompatibilityReport with analysis results
        """
        project_path = Path(project_path)
        logger.info(f"Analyzing macros in dbt project at {project_path}")

        report = MacroCompatibilityReport()

        # Find all macro files
        macro_dir = project_path / "macros"
        if not macro_dir.exists():
            logger.warning(f"No macros directory found at {macro_dir}")
            return report

        macro_files = list(macro_dir.rglob("*.sql"))
        logger.debug(f"Found {len(macro_files)} macro files")

        # Extract macro names
        custom_macros = self._extract_macro_names(macro_files)
        report.custom_macros = sorted(custom_macros)

        # Scan models for macro usage
        builtin_macros = self._scan_models_for_builtins(project_path)
        report.builtin_macros = sorted(builtin_macros)

        # Categorize builtins
        for macro in builtin_macros:
            if macro in self.SUPPORTED_BUILTINS:
                report.supported_builtins.append(macro)
            else:
                report.needs_review.append(macro)
                report.compatibility_notes[macro] = "May require manual review or conversion"

        # Analyze custom macros
        for macro in custom_macros:
            report.needs_review.append(macro)
            report.compatibility_notes[macro] = "Custom macro - verify compatibility with SQLMesh"

        report.total_macros = len(builtin_macros) + len(custom_macros)

        logger.info(f"Macro analysis complete: {report.summary()}")

        return report

    def _extract_macro_names(self, macro_files: List[Path]) -> Set[str]:
        """Extract macro names from macro files.

        Args:
            macro_files: List of macro file paths

        Returns:
            Set of macro names
        """
        macro_names = set()
        macro_pattern = re.compile(r"{%\s*macro\s+(\w+)\s*\(")

        for macro_file in macro_files:
            try:
                with open(macro_file, "r") as f:
                    content = f.read()
                    matches = macro_pattern.findall(content)
                    macro_names.update(matches)
            except IOError as e:
                logger.warning(f"Could not read {macro_file}: {e}")

        return macro_names

    def _scan_models_for_builtins(self, project_path: Path) -> Set[str]:
        """Scan model files for built-in macro usage.

        Args:
            project_path: Path to the dbt project

        Returns:
            Set of built-in macro names found
        """
        builtins = set()
        model_dir = project_path / "models"

        if not model_dir.exists():
            return builtins

        model_files = list(model_dir.rglob("*.sql"))

        # Patterns for common builtins
        patterns = {
            "ref": re.compile(r"{{\s*ref\s*\("),
            "source": re.compile(r"{{\s*source\s*\("),
            "config": re.compile(r"{{\s*config\s*\("),
            "is_incremental": re.compile(r"{{\s*is_incremental\s*\("),
            "var": re.compile(r"{{\s*var\s*\("),
            "this": re.compile(r"{{\s*this"),
            "target": re.compile(r"{{\s*target\."),
            "env_var": re.compile(r"{{\s*env_var\s*\("),
        }

        for model_file in model_files:
            try:
                with open(model_file, "r") as f:
                    content = f.read()

                    for macro_name, pattern in patterns.items():
                        if pattern.search(content):
                            builtins.add(macro_name)

            except IOError as e:
                logger.warning(f"Could not read {model_file}: {e}")

        return builtins

    def print_compatibility_report(self, report: MacroCompatibilityReport) -> None:
        """Print a formatted compatibility report.

        Args:
            report: MacroCompatibilityReport to print
        """
        print("\nMacro Compatibility Report")
        print("=" * 80)
        print(f"\nTotal Macros: {report.total_macros}")
        print(f"  Built-in: {len(report.builtin_macros)}")
        print(f"  Custom: {len(report.custom_macros)}")

        print("\n\nSupported Built-in Macros:")
        print("-" * 80)
        if report.supported_builtins:
            for macro in sorted(report.supported_builtins):
                print(f"  ✓ {macro}")
        else:
            print("  None found")

        print("\n\nMacros Needing Review:")
        print("-" * 80)
        if report.needs_review:
            for macro in sorted(report.needs_review):
                note = report.compatibility_notes.get(macro, "No note")
                print(f"  ⚠ {macro}")
                print(f"    {note}")
        else:
            print("  None")

        print("\n" + "=" * 80)
