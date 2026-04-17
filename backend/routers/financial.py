from fastapi import APIRouter, Query

from models.schemas import BalanceData, BalanceResponse, IncomeData, IncomeResponse
from services.financial_data import get_balance_data, get_income_data

router = APIRouter(prefix="/stock", tags=["financial"])


@router.get("/{symbol}/financial/income", response_model=IncomeResponse)
def income_statement(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    freq: str = Query("yearly", description="Frequency: 'yearly' or 'quarterly'"),
) -> IncomeResponse:
    """Get income statement data for a stock."""
    data = get_income_data(symbol=symbol, market=market, freq=freq)
    items = [IncomeData(**d) for d in data]
    return IncomeResponse(code=symbol, data=items)


@router.get("/{symbol}/financial/balance", response_model=BalanceResponse)
def balance_sheet(
    symbol: str,
    market: str = Query("a", description="Market: 'a' or 'hk'"),
    freq: str = Query("yearly", description="Frequency: 'yearly' or 'quarterly'"),
) -> BalanceResponse:
    """Get balance sheet data for a stock."""
    data = get_balance_data(symbol=symbol, market=market, freq=freq)
    items = [BalanceData(**d) for d in data]
    return BalanceResponse(code=symbol, data=items)
