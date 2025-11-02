import os
from pathlib import Path


def test_env_example_exists():
    assert Path("sentient-portfolio-analyst/.env.example").exists()


def test_portfolio_csv_exists_and_has_rows():
    p = Path("sentient-portfolio-analyst/portfolio.csv")
    assert p.exists()
    content = p.read_text().strip().splitlines()
    assert len(content) >= 2


def test_requirements_contains_streamlit_and_pathway():
    req = Path("sentient-portfolio-analyst/requirements.txt").read_text()
    assert "streamlit" in req
    assert "pathway" in req