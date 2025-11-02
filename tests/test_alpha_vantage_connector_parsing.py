import importlib.util
import os


def load_app_module():
    module_name = "spa_app_av"
    file_path = os.path.join(os.path.dirname(__file__), "..", "app.py")
    file_path = os.path.abspath(file_path)
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)  # type: ignore[attr-defined]
    return module


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload
        self.text = "fake"

    def json(self):
        return self._payload

    def raise_for_status(self):
        return None


def test_alpha_vantage_fetch_quote_parsing(monkeypatch):
    app = load_app_module()

    payload = {
        "Global Quote": {
            "01. symbol": "AAPL",
            "05. price": "250.00",
            "10. change percent": "1.25%",
        }
    }

    def fake_get(url, params=None, timeout=0):
        return FakeResponse(payload)

    # Patch requests.get used inside app.AlphaVantageConnector
    import requests
    monkeypatch.setattr(requests, "get", fake_get)

    connector = app.AlphaVantageConnector(["AAPL"], api_key="test", poll_interval=60)
    result = connector._fetch_quote("AAPL")

    assert result is not None
    assert result["ticker"] == "AAPL"
    assert result["price"] == 250.0
    assert abs(result["change_percent"] - 1.25) < 1e-6