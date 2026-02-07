"""
Tests for the project assessment module.
"""

import sys
from pathlib import Path

import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.assessment.project_scanner import DbtProjectScanner, ProjectInventory


@pytest.fixture
def sample_project_path():
    """Fixture providing path to sample dbt project."""
    return Path(__file__).parent.parent / "examples" / "sample_dbt_project"


def test_project_scanner_initialization(sample_project_path):
    """Test that scanner initializes correctly."""
    scanner = DbtProjectScanner(sample_project_path)
    assert scanner.project_path == sample_project_path
    assert scanner.config is None


def test_project_scanner_scan(sample_project_path):
    """Test that scanner can scan the sample project."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()

    assert isinstance(inventory, ProjectInventory)
    assert inventory.project_name == "sample_shop"
    assert inventory.project_path == sample_project_path


def test_project_scanner_finds_models(sample_project_path):
    """Test that scanner finds all models in sample project."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()

    # Sample project has 2 models: stg_orders, customer_orders
    assert len(inventory.models) == 2

    model_names = [m.stem for m in inventory.models]
    assert "stg_orders" in model_names
    assert "customer_orders" in model_names


def test_project_scanner_finds_seeds(sample_project_path):
    """Test that scanner finds all seeds in sample project."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()

    # Sample project has 1 seed: order_statuses.csv
    assert len(inventory.seeds) == 1
    assert inventory.seeds[0].stem == "order_statuses"


def test_project_scanner_finds_macros(sample_project_path):
    """Test that scanner finds all macros in sample project."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()

    # Sample project has 1 macro: cents_to_dollars
    assert len(inventory.macros) == 1
    assert inventory.macros[0].stem == "cents_to_dollars"


def test_project_scanner_finds_tests(sample_project_path):
    """Test that scanner finds all tests in sample project."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()

    # Sample project has 1 test: assert_positive_revenue
    assert len(inventory.tests) == 1
    assert inventory.tests[0].stem == "assert_positive_revenue"


def test_project_scanner_finds_sources(sample_project_path):
    """Test that scanner finds all sources in sample project."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()

    # Sample project has 1 source: raw
    assert len(inventory.sources) == 1
    assert "raw" in inventory.sources


def test_project_scanner_summary(sample_project_path):
    """Test that scanner produces valid summary."""
    scanner = DbtProjectScanner(sample_project_path)
    inventory = scanner.scan()
    summary = inventory.summary()

    assert isinstance(summary, dict)
    assert "project_name" in summary
    assert "counts" in summary
    assert summary["counts"]["models"] == 2
    assert summary["counts"]["seeds"] == 1
    assert summary["counts"]["macros"] == 1
    assert summary["counts"]["tests"] == 1
    assert summary["counts"]["sources"] == 1


def test_project_scanner_invalid_path():
    """Test that scanner raises error for invalid path."""
    invalid_path = Path("/nonexistent/path")
    scanner = DbtProjectScanner(invalid_path)

    with pytest.raises(FileNotFoundError):
        scanner.scan()


def test_project_scanner_missing_dbt_project():
    """Test that scanner raises error when dbt_project.yml is missing."""
    # Use a path that exists but isn't a dbt project
    invalid_path = Path(__file__).parent
    scanner = DbtProjectScanner(invalid_path)

    with pytest.raises(FileNotFoundError):
        scanner.scan()
