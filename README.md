# dbt Project Migration to SQLMesh

A comprehensive workflow for migrating existing dbt projects to run under SQLMesh, enabling virtual environments, plan/apply workflows, and multi-dialect SQL support.

## Overview

### What
This workflow guides you through migrating an existing dbt project to SQLMesh, allowing you to run your dbt models while leveraging SQLMesh's advanced features.

### Why
Migrating to SQLMesh provides:
- **Virtual Environments**: Isolated development without warehouse costs
- **Plan/Apply Workflow**: Terraform-like safe deployments with change previews
- **Multi-Dialect Support**: Run the same project across different SQL engines
- **Advanced State Management**: Sophisticated metadata and versioning system
- **Incremental Processing**: Run only necessary transformations

### When
Use this workflow when you have an existing dbt project and want to:
- Reduce warehouse costs for development and testing
- Implement safer deployment workflows
- Support multiple database engines
- Gain better visibility into data transformation changes

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd workflow-tobikodata-sqlmesh-dbt-project-migration

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run complete migration workflow
python scripts/run_migration.py /path/to/dbt/project

# Or run individual steps
python scripts/assess_project.py /path/to/dbt/project
python scripts/validate_migration.py /path/to/dbt/project
```

## Project Structure

```
workflow-tobikodata-sqlmesh-dbt-project-migration/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── .gitignore                         # Git ignore patterns
├── config/
│   └── sqlmesh_dbt_defaults.yaml     # Default SQLMesh config for dbt
├── src/
│   ├── assessment/
│   │   └── project_scanner.py        # Inventory dbt project assets
│   ├── initialization/
│   │   └── sqlmesh_init.py           # Initialize SQLMesh in dbt project
│   ├── discovery/
│   │   └── model_mapper.py           # Map dbt models to SQLMesh kinds
│   ├── translation/
│   │   └── macro_translator.py       # Translate Jinja macros
│   ├── validation/
│   │   └── migration_validator.py    # Validate migration
│   └── conversion/
│       └── full_converter.py         # Full dbt→SQLMesh conversion
├── scripts/
│   ├── run_migration.py              # Main entry point
│   ├── assess_project.py             # Run assessment only
│   └── validate_migration.py         # Run validation only
├── examples/
│   └── sample_dbt_project/           # Example dbt project
└── tests/
    └── test_assessment.py            # Unit tests
```

## Configuration

### Default SQLMesh Configuration

The workflow creates a `sqlmesh.yaml` file with sensible defaults for dbt projects:

```yaml
dbt:
  infer_state_schema_name: true
virtual_environment_mode: dev_only
plan:
  always_recreate_environment: true
model_defaults:
  start: "1 week ago"
```

You can customize this configuration after initialization based on your needs.

## Detailed Usage Guide

### Step 1: Project Assessment

Inventory your dbt project to understand its structure and assets.

```bash
python scripts/assess_project.py /path/to/dbt/project
```

This step:
- Scans for models, seeds, sources, tests, macros, and packages
- Reports materialization types found
- Identifies potential migration complexity

### Step 2: SQLMesh Initialization

Initialize SQLMesh in your dbt project using the dbt template.

```python
from src.initialization.sqlmesh_init import SqlmeshInitializer

initializer = SqlmeshInitializer()
initializer.initialize("/path/to/dbt/project", engine_type="duckdb")
```

This step:
- Creates `sqlmesh.yaml` with dbt-specific defaults
- Validates dbt project structure
- Prepares the project for SQLMesh operations

### Step 3: Model Discovery and Mapping

Load the dbt manifest and map materializations to SQLMesh kinds.

```python
from src.discovery.model_mapper import ModelMapper

mapper = ModelMapper()
mapping = mapper.map_models("/path/to/dbt/project")
```

Materialization mappings:
- `table` → `FullKind`
- `view` → `ViewKind`
- `incremental` (delete+insert, insert_overwrite) → `IncrementalByTimeRangeKind`
- `incremental` (merge) → `IncrementalByUniqueKeyKind`
- `ephemeral` → `EmbeddedKind`
- `snapshot` (timestamp) → `SCDType2ByTimeKind`
- `snapshot` (check) → `SCDType2ByColumnKind`

### Step 4: Macro and Jinja Translation

Analyze dbt Jinja macros and their compatibility with SQLMesh.

```python
from src.translation.macro_translator import MacroTranslator

translator = MacroTranslator()
report = translator.analyze_macros("/path/to/dbt/project")
```

This step:
- Identifies built-in vs custom macros
- Reports compatibility status
- Flags macros requiring manual review

Supported built-in macros:
- `ref()`, `source()`, `config()`
- `is_incremental()`, `var()`
- `this`, `target`
- Most dbt core utilities

### Step 5: Validation and Testing

Run SQLMesh plan and test to validate the migration.

```bash
python scripts/validate_migration.py /path/to/dbt/project
```

This step:
- Creates a SQLMesh plan (dry run)
- Executes all dbt tests through SQLMesh
- Reports validation results

### Step 6: Optional Full Conversion

Convert dbt models to native SQLMesh format (optional).

```python
from src.conversion.full_converter import FullConverter

converter = FullConverter()
converter.convert("/path/to/dbt/project", output_path="/path/to/output")
```

This step:
- Converts Jinja `ref()` to direct model references
- Creates native SQLMesh model files
- Preserves original dbt project for rollback

## Example Project

The `examples/sample_dbt_project/` directory contains a minimal but complete dbt project you can use to test the migration workflow:

```bash
python scripts/run_migration.py examples/sample_dbt_project
```

## Troubleshooting

### Common Issues

1. **Missing dbt_project.yml**: Ensure your project has a valid `dbt_project.yml` file
2. **Profile Configuration**: Verify your `profiles.yml` is correctly configured
3. **Package Dependencies**: Run `dbt deps` to install required packages before migration
4. **Macro Compatibility**: Some custom macros may require manual translation

### Getting Help

- SQLMesh Documentation: https://sqlmesh.readthedocs.io/
- dbt Documentation: https://docs.getdbt.com/
- SQLMesh dbt Integration: https://sqlmesh.readthedocs.io/en/stable/integrations/dbt/

## Contributing

Contributions are welcome! Please ensure:
- All functions have type hints
- All classes and methods have docstrings
- Unit tests pass
- Code follows PEP 8 style guidelines

## License

This workflow is provided as-is for use with SQLMesh and dbt projects.

## References

- [SQLMesh Documentation](https://sqlmesh.readthedocs.io/)
- [SQLMesh dbt Integration](https://sqlmesh.readthedocs.io/en/stable/integrations/dbt/)
- [dbt Documentation](https://docs.getdbt.com/)
- [SQLMesh GitHub Repository](https://github.com/TobikoData/sqlmesh)
