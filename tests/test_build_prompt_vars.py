import importlib.util
import os


def load_app_module():
    """Dynamically load app.py as a module for testing."""
    module_name = "spa_app"
    file_path = os.path.join(os.path.dirname(__file__), "..", "app.py")
    file_path = os.path.abspath(file_path)
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)  # type: ignore[attr-defined]
    return module


def test_build_prompt_vars_basic():
    app = load_app_module()
    vars_dict = app.build_prompt_vars("AAPL", 10, 2500.0, 250.0, 1.5)
    assert vars_dict["ticker"] == "AAPL"
    assert vars_dict["shares"] == 10
    assert vars_dict["market_value"] == 2500.0
    assert vars_dict["price"] == 250.0
    assert vars_dict["change_percent"] == 1.5