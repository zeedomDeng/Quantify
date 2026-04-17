from fastapi import APIRouter, Query

from models.schemas import HeatmapResponse, HeatmapSector
from services.market_data import get_market_heatmap

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/heatmap", response_model=HeatmapResponse)
def market_heatmap(
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    type: str = Query("industry", description="Board type: 'industry' or 'concept'"),
) -> HeatmapResponse:
    """Get market sector heatmap data."""
    data = get_market_heatmap(market=market, board_type=type)
    items = [HeatmapSector(**d) for d in data]
    return HeatmapResponse(data=items)
