"""
Model Mapper

Maps dbt materialization types to SQLMesh model kinds.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class MaterializationMapping:
    """Mapping information for dbt to SQLMesh conversion."""

    dbt_materialization: str
    sqlmesh_kind: str
    description: str
    model_count: int = 0


class ModelMapper:
    """Maps dbt models to SQLMesh model kinds."""

    # Define materialization mappings
    MATERIALIZATION_MAP = {
        "table": MaterializationMapping(
            dbt_materialization="table",
            sqlmesh_kind="FULL",
            description="Full refresh models that rebuild the entire table",
        ),
        "view": MaterializationMapping(
            dbt_materialization="view",
            sqlmesh_kind="VIEW",
            description="Views that are recreated on each run",
        ),
        "incremental_time": MaterializationMapping(
            dbt_materialization="incremental (delete+insert/insert_overwrite)",
            sqlmesh_kind="INCREMENTAL_BY_TIME_RANGE",
            description="Time-based incremental models",
        ),
        "incremental_unique": MaterializationMapping(
            dbt_materialization="incremental (merge)",
            sqlmesh_kind="INCREMENTAL_BY_UNIQUE_KEY",
            description="Unique key-based incremental models",
        ),
        "ephemeral": MaterializationMapping(
            dbt_materialization="ephemeral",
            sqlmesh_kind="EMBEDDED",
            description="CTEs that are embedded into dependent models",
        ),
        "snapshot_timestamp": MaterializationMapping(
            dbt_materialization="snapshot (timestamp)",
            sqlmesh_kind="SCD_TYPE_2_BY_TIME",
            description="SCD Type 2 tracking with timestamp strategy",
        ),
        "snapshot_check": MaterializationMapping(
            dbt_materialization="snapshot (check)",
            sqlmesh_kind="SCD_TYPE_2_BY_COLUMN",
            description="SCD Type 2 tracking with column check strategy",
        ),
    }

    def __init__(self):
        """Initialize the model mapper."""
        pass

    def map_models(self, project_path: Path) -> Dict[str, any]:
        """Map dbt models to SQLMesh kinds.

        Args:
            project_path: Path to the dbt project

        Returns:
            Dictionary with mapping information and model counts

        Raises:
            ImportError: If SQLMesh is not installed
        """
        project_path = Path(project_path)
        logger.info(f"Mapping models in dbt project at {project_path}")

        mapping_info = {
            "project_path": str(project_path),
            "mappings": self._get_mapping_table(),
            "model_counts": {},
        }

        try:
            # Try to load models using SQLMesh Context
            from sqlmesh import Context

            context = Context(paths=project_path)
            models = context.models

            # Count models by kind
            kind_counts: Dict[str, int] = {}
            for model_name, model in models.items():
                kind = str(model.kind.name) if hasattr(model.kind, "name") else str(type(model.kind).__name__)
                kind_counts[kind] = kind_counts.get(kind, 0) + 1

            mapping_info["model_counts"] = kind_counts
            logger.info(f"Mapped {len(models)} models: {kind_counts}")

        except ImportError:
            logger.warning(
                "SQLMesh not available. Install with: pip install sqlmesh"
            )
            mapping_info["model_counts"] = {"error": "SQLMesh not installed"}

        except Exception as e:
            logger.warning(f"Could not load models via SQLMesh Context: {e}")
            mapping_info["model_counts"] = {"error": str(e)}

        return mapping_info

    def _get_mapping_table(self) -> List[Dict[str, str]]:
        """Get the materialization mapping table.

        Returns:
            List of dictionaries with mapping information
        """
        return [
            {
                "dbt_materialization": mapping.dbt_materialization,
                "sqlmesh_kind": mapping.sqlmesh_kind,
                "description": mapping.description,
            }
            for mapping in self.MATERIALIZATION_MAP.values()
        ]

    def get_mapping_for_materialization(
        self, materialization: str, strategy: Optional[str] = None
    ) -> Optional[MaterializationMapping]:
        """Get SQLMesh kind for a dbt materialization.

        Args:
            materialization: dbt materialization type
            strategy: Optional strategy for incremental/snapshot models

        Returns:
            MaterializationMapping or None if not found
        """
        if materialization == "table":
            return self.MATERIALIZATION_MAP["table"]
        elif materialization == "view":
            return self.MATERIALIZATION_MAP["view"]
        elif materialization == "incremental":
            if strategy in ["delete+insert", "insert_overwrite"]:
                return self.MATERIALIZATION_MAP["incremental_time"]
            elif strategy == "merge":
                return self.MATERIALIZATION_MAP["incremental_unique"]
            else:
                # Default to time-based for unspecified strategy
                return self.MATERIALIZATION_MAP["incremental_time"]
        elif materialization == "ephemeral":
            return self.MATERIALIZATION_MAP["ephemeral"]
        elif materialization == "snapshot":
            if strategy == "timestamp":
                return self.MATERIALIZATION_MAP["snapshot_timestamp"]
            elif strategy == "check":
                return self.MATERIALIZATION_MAP["snapshot_check"]

        return None

    def print_mapping_table(self) -> None:
        """Print the materialization mapping table in a readable format."""
        print("\nDBT to SQLMesh Materialization Mappings:")
        print("=" * 80)

        for mapping in self.MATERIALIZATION_MAP.values():
            print(f"\ndbt: {mapping.dbt_materialization}")
            print(f"  → SQLMesh: {mapping.sqlmesh_kind}")
            print(f"  Description: {mapping.description}")

        print("\n" + "=" * 80)
