"""
SQLMesh Initializer

Initializes SQLMesh in a dbt project using the dbt template.
"""

import logging
import shutil
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)


class SqlmeshInitializer:
    """Initializes SQLMesh configuration in a dbt project."""

    def __init__(self):
        """Initialize the SQLMesh initializer."""
        pass

    def initialize(
        self,
        project_path: Path,
        engine_type: Optional[str] = None,
        config_template: Optional[Path] = None,
    ) -> None:
        """Initialize SQLMesh in the dbt project.

        Args:
            project_path: Path to the dbt project directory
            engine_type: Optional engine type override (e.g., 'duckdb', 'snowflake')
            config_template: Optional path to custom config template

        Raises:
            FileNotFoundError: If dbt_project.yml is not found
            ValueError: If project is already initialized with SQLMesh
        """
        project_path = Path(project_path)
        logger.info(f"Initializing SQLMesh in dbt project at {project_path}")

        # Validate dbt project
        self._validate_dbt_project(project_path)

        # Check if already initialized
        sqlmesh_config = project_path / "sqlmesh.yaml"
        if sqlmesh_config.exists():
            raise ValueError(
                f"SQLMesh already initialized at {project_path}. "
                f"Found existing {sqlmesh_config}"
            )

        # Create SQLMesh configuration
        self._create_sqlmesh_config(project_path, engine_type, config_template)

        logger.info(f"SQLMesh initialization complete at {project_path}")

    def _validate_dbt_project(self, project_path: Path) -> None:
        """Validate that the directory contains a valid dbt project.

        Args:
            project_path: Path to validate

        Raises:
            FileNotFoundError: If dbt_project.yml is not found
        """
        dbt_project_file = project_path / "dbt_project.yml"

        if not project_path.exists():
            raise FileNotFoundError(f"Project path does not exist: {project_path}")

        if not dbt_project_file.exists():
            raise FileNotFoundError(
                f"dbt_project.yml not found at {dbt_project_file}. "
                "Please ensure you're pointing to a valid dbt project."
            )

        logger.debug(f"Validated dbt project at {project_path}")

    def _create_sqlmesh_config(
        self,
        project_path: Path,
        engine_type: Optional[str],
        config_template: Optional[Path],
    ) -> None:
        """Create SQLMesh configuration file.

        Args:
            project_path: Path to the dbt project
            engine_type: Optional engine type
            config_template: Optional custom config template
        """
        sqlmesh_config_path = project_path / "sqlmesh.yaml"

        # Load template
        if config_template and config_template.exists():
            config = self._load_config_template(config_template)
        else:
            config = self._get_default_config()

        # Add engine type if specified
        if engine_type:
            config["default_connection"] = {
                "type": engine_type,
            }

            # Add engine-specific defaults
            if engine_type == "duckdb":
                config["default_connection"]["database"] = ":memory:"
            elif engine_type == "snowflake":
                config["default_connection"]["account"] = "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
                config["default_connection"]["warehouse"] = "{{ env_var('SNOWFLAKE_WAREHOUSE') }}"
                config["default_connection"]["database"] = "{{ env_var('SNOWFLAKE_DATABASE') }}"
                config["default_connection"]["user"] = "{{ env_var('SNOWFLAKE_USER') }}"
                config["default_connection"]["password"] = "{{ env_var('SNOWFLAKE_PASSWORD') }}"

        # Write configuration
        with open(sqlmesh_config_path, "w") as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        logger.info(f"Created SQLMesh configuration at {sqlmesh_config_path}")

    def _load_config_template(self, template_path: Path) -> dict:
        """Load configuration from template file.

        Args:
            template_path: Path to template YAML file

        Returns:
            Dictionary with configuration
        """
        with open(template_path, "r") as f:
            return yaml.safe_load(f)

    def _get_default_config(self) -> dict:
        """Get default SQLMesh configuration for dbt projects.

        Returns:
            Dictionary with default configuration
        """
        return {
            "dbt": {
                "infer_state_schema_name": True,
            },
            "virtual_environment_mode": "dev_only",
            "plan": {
                "always_recreate_environment": True,
            },
            "model_defaults": {
                "start": "1 week ago",
            },
        }
