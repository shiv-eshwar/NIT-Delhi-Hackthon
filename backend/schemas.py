from typing import List, Optional
from pydantic import BaseModel, Field


class PositionIn(BaseModel):
    ticker: str = Field(..., description="Stock symbol, e.g., AAPL")
    shares: int = Field(..., ge=0, description="Number of shares held")
    buy_price: float = Field(..., ge=0.0, description="Purchase price per share")


class PositionOut(BaseModel):
    ticker: str
    shares: int
    buy_price: float
    current_price: float
    total_value: float
    gain_loss: float
    gain_loss_percent: float
    recommendation: str


class PortfolioResponse(BaseModel):
    items: List[PositionOut]


class PortfolioSummary(BaseModel):
    total_portfolio_value: float
    total_cost_basis: float
    total_gain_loss: float
    total_gain_loss_percent: float


class AnalysisItem(BaseModel):
    ticker: str
    current_price: float
    change_percent: float
    sentiment_score: int
    sentiment_label: str
    recommendation: str
    explanation: Optional[str]
    technical: List[str]
    fundamental: List[str]
    news_summary: List[str]


class AnalysisResponse(BaseModel):
    summary_counts: dict
    items: List[AnalysisItem]


class RecommendationSummary(BaseModel):
    buy: int
    hold: int
    sell: int


class HealthResponse(BaseModel):
    status: str
    pipeline_running: bool
    portfolio_file_present: bool
    explanations_file_present: bool