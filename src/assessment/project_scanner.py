"""
dbt Project Scanner

Scans and inventories assets in a dbt project including models, seeds,
macros, tests, sources, and packages.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


@dataclass
class ProjectInventory:
    """Inventory of dbt project assets."""

    project_name: str
    project_path: Path
    models: List[Path] = field(default_factory=list)
    seeds: List[Path] = field(default_factory=list)
    macros: List[Path] = field(default_factory=list)
    tests: List[Path] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    snapshots: List[Path] = field(default_factory=list)
    packages: List[str] = field(default_factory=list)
    materializations: Dict[str, int] = field(default_factory=dict)

    def summary(self) -> Dict[str, any]:
        """Generate a summary dictionary of the inventory.

        Returns:
            Dictionary with counts and details of project assets
        """
        return {
            "project_name": self.project_name,
            "project_path": str(self.project_path),
            "counts": {
                "models": len(self.models),
                "seeds": len(self.seeds),
                "macros": len(self.macros),
                "tests": len(self.tests),
                "sources": len(self.sources),
                "snapshots": len(self.snapshots),
                "packages": len(self.packages),
            },
            "materializations": self.materializations,
        }


class DbtProjectScanner:
    """Scanner for dbt project structure and assets."""

    def __init__(self, project_path: Path):
        """Initialize the scanner.

        Args:
            project_path: Path to the dbt project directory
        """
        self.project_path = Path(project_path)
        self.config: Optional[Dict] = None

    def scan(self) -> ProjectInventory:
        """Scan the dbt project and return inventory.

        Returns:
            ProjectInventory with all discovered assets

        Raises:
            FileNotFoundError: If dbt_project.yml is not found
            ValueError: If dbt_project.yml is invalid
        """
        logger.info(f"Scanning dbt project at {self.project_path}")

        # Load project configuration
        self.config = self._load_project_config()
        project_name = self.config.get("name", "unknown")

        # Initialize inventory
        inventory = ProjectInventory(
            project_name=project_name,
            project_path=self.project_path,
        )

        # Scan for different asset types
        inventory.models = self._scan_models()
        inventory.seeds = self._scan_seeds()
        inventory.macros = self._scan_macros()
        inventory.tests = self._scan_tests()
        inventory.sources = self._scan_sources()
        inventory.snapshots = self._scan_snapshots()
        inventory.packages = self._scan_packages()
        inventory.materializations = self._analyze_materializations(inventory.models)

        logger.info(f"Scan complete: {inventory.summary()}")

        return inventory

    def _load_project_config(self) -> Dict:
        """Load and parse dbt_project.yml.

        Returns:
            Dictionary with project configuration

        Raises:
            FileNotFoundError: If dbt_project.yml is not found
            ValueError: If dbt_project.yml is invalid
        """
        config_path = self.project_path / "dbt_project.yml"

        if not config_path.exists():
            raise FileNotFoundError(
                f"dbt_project.yml not found at {config_path}. "
                "Please ensure you're pointing to a valid dbt project."
            )

        try:
            with open(config_path, "r") as f:
                config = yaml.safe_load(f)

            if not config:
                raise ValueError("dbt_project.yml is empty")

            return config

        except yaml.YAMLError as e:
            raise ValueError(f"Invalid dbt_project.yml: {e}")

    def _scan_models(self) -> List[Path]:
        """Scan for model files.

        Returns:
            List of paths to model SQL files
        """
        model_paths = self.config.get("model-paths", ["models"])
        models = []

        for model_path in model_paths:
            model_dir = self.project_path / model_path
            if model_dir.exists():
                models.extend(model_dir.rglob("*.sql"))

        logger.debug(f"Found {len(models)} models")
        return sorted(models)

    def _scan_seeds(self) -> List[Path]:
        """Scan for seed files.

        Returns:
            List of paths to seed CSV files
        """
        seed_paths = self.config.get("seed-paths", ["seeds"])
        seeds = []

        for seed_path in seed_paths:
            seed_dir = self.project_path / seed_path
            if seed_dir.exists():
                seeds.extend(seed_dir.rglob("*.csv"))

        logger.debug(f"Found {len(seeds)} seeds")
        return sorted(seeds)

    def _scan_macros(self) -> List[Path]:
        """Scan for macro files.

        Returns:
            List of paths to macro SQL files
        """
        macro_paths = self.config.get("macro-paths", ["macros"])
        macros = []

        for macro_path in macro_paths:
            macro_dir = self.project_path / macro_path
            if macro_dir.exists():
                macros.extend(macro_dir.rglob("*.sql"))

        logger.debug(f"Found {len(macros)} macros")
        return sorted(macros)

    def _scan_tests(self) -> List[Path]:
        """Scan for test files.

        Returns:
            List of paths to test SQL files
        """
        test_paths = self.config.get("test-paths", ["tests"])
        tests = []

        for test_path in test_paths:
            test_dir = self.project_path / test_path
            if test_dir.exists():
                tests.extend(test_dir.rglob("*.sql"))

        logger.debug(f"Found {len(tests)} tests")
        return sorted(tests)

    def _scan_sources(self) -> List[str]:
        """Scan for source definitions in schema.yml files.

        Returns:
            List of source names
        """
        sources = []
        model_paths = self.config.get("model-paths", ["models"])

        for model_path in model_paths:
            model_dir = self.project_path / model_path
            if model_dir.exists():
                for schema_file in model_dir.rglob("*.yml"):
                    try:
                        with open(schema_file, "r") as f:
                            schema = yaml.safe_load(f)
                            if schema and "sources" in schema:
                                for source in schema["sources"]:
                                    sources.append(source.get("name", "unknown"))
                    except (yaml.YAMLError, IOError) as e:
                        logger.warning(f"Could not parse {schema_file}: {e}")

        logger.debug(f"Found {len(sources)} sources")
        return sorted(set(sources))

    def _scan_snapshots(self) -> List[Path]:
        """Scan for snapshot files.

        Returns:
            List of paths to snapshot SQL files
        """
        snapshot_paths = self.config.get("snapshot-paths", ["snapshots"])
        snapshots = []

        for snapshot_path in snapshot_paths:
            snapshot_dir = self.project_path / snapshot_path
            if snapshot_dir.exists():
                snapshots.extend(snapshot_dir.rglob("*.sql"))

        logger.debug(f"Found {len(snapshots)} snapshots")
        return sorted(snapshots)

    def _scan_packages(self) -> List[str]:
        """Scan for installed packages.

        Returns:
            List of package names
        """
        packages = []

        # Check packages.yml
        packages_file = self.project_path / "packages.yml"
        if packages_file.exists():
            try:
                with open(packages_file, "r") as f:
                    packages_config = yaml.safe_load(f)
                    if packages_config and "packages" in packages_config:
                        for package in packages_config["packages"]:
                            if "package" in package:
                                packages.append(package["package"])
            except (yaml.YAMLError, IOError) as e:
                logger.warning(f"Could not parse packages.yml: {e}")

        # Check installed packages directory
        packages_dir = self.project_path / "dbt_packages"
        if packages_dir.exists():
            for item in packages_dir.iterdir():
                if item.is_dir():
                    packages.append(item.name)

        logger.debug(f"Found {len(packages)} packages")
        return sorted(set(packages))

    def _analyze_materializations(self, models: List[Path]) -> Dict[str, int]:
        """Analyze materialization types in models.

        Args:
            models: List of model file paths

        Returns:
            Dictionary mapping materialization types to counts
        """
        materializations: Dict[str, int] = {}

        for model_path in models:
            try:
                with open(model_path, "r") as f:
                    content = f.read()

                    # Look for config blocks with materialized
                    if "materialized" in content:
                        # Simple pattern matching - could be enhanced
                        if "'table'" in content or '"table"' in content:
                            materializations["table"] = materializations.get("table", 0) + 1
                        elif "'view'" in content or '"view"' in content:
                            materializations["view"] = materializations.get("view", 0) + 1
                        elif "'incremental'" in content or '"incremental"' in content:
                            materializations["incremental"] = materializations.get("incremental", 0) + 1
                        elif "'ephemeral'" in content or '"ephemeral"' in content:
                            materializations["ephemeral"] = materializations.get("ephemeral", 0) + 1
                    else:
                        # Default materialization is view in dbt
                        materializations["view"] = materializations.get("view", 0) + 1

            except IOError as e:
                logger.warning(f"Could not read {model_path}: {e}")

        return materializations
