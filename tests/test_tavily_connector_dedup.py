import importlib.util
import os


def load_app_module():
    module_name = "spa_app_tv"
    file_path = os.path.join(os.path.dirname(__file__), "..", "app.py")
    file_path = os.path.abspath(file_path)
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)  # type: ignore[attr-defined]
    return module


class FakeTavily:
    def search(self, query, search_depth, max_results, include_domains):
        return {
            "results": [
                {
                    "url": "https://reuters.com/aapl-news-1",
                    "content": "Apple beats earnings.",
                    "source": "reuters.com",
                },
                {
                    "url": "https://reuters.com/aapl-news-1",
                    "content": "Duplicate entry should be ignored.",
                    "source": "reuters.com",
                },
                {
                    "url": "https://bloomberg.com/aapl-news-2",
                    "content": "Apple launches new product.",
                    "source": "bloomberg.com",
                },
            ]
        }


def test_tavily_dedup_and_next_calls(monkeypatch):
    app = load_app_module()
    connector = app.TavilyNewsConnector(["AAPL"], api_key="test", poll_interval=300)
    # Inject fake Tavily client
    connector.tavily = FakeTavily()

    captured = []

    def fake_next(**kwargs):
        captured.append(kwargs)

    # Patch next to capture outputs
    connector.next = fake_next  # type: ignore

    connector._fetch_news("AAPL")

    # Should have deduplicated and only yielded two unique URLs
    assert len(captured) == 2
    urls = {item["url"] for item in captured}
    assert "https://reuters.com/aapl-news-1" in urls
    assert "https://bloomberg.com/aapl-news-2" in urls
    # Ensure seen_urls tracks dedup
    assert len(connector.seen_urls) == 2