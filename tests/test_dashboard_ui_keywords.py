import os


def test_dashboard_contains_tabs():
    # Verify that the Streamlit app uses tabbed navigation for UI polish
    dashboard_path = os.path.join(os.path.dirname(__file__), "..", "dashboard.py")
    dashboard_path = os.path.abspath(dashboard_path)
    with open(dashboard_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert "st.tabs([\"Portfolio\", \"AI Insights\", \"Analytics\"])" in content