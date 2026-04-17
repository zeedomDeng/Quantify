def detect_market(symbol: str) -> str:
    """Detect the market based on the symbol length.

    6-digit symbols are A-shares, 5-digit symbols are HK stocks.
    """
    stripped = symbol.strip()
    if len(stripped) == 6:
        return "a"
    elif len(stripped) == 5:
        return "hk"
    return "a"


def get_exchange_prefix(symbol: str) -> str:
    """Return the exchange prefix for an A-share symbol.

    Symbols starting with 000, 001, 002, or 003 belong to Shenzhen (SZ).
    All others belong to Shanghai (SH).
    """
    stripped = symbol.strip()
    if stripped[:3] in ("000", "001", "002", "003"):
        return "SZ"
    return "SH"


def format_em_symbol(symbol: str) -> str:
    """Format a symbol in the East-Money style, e.g. 'SH600036' or 'SZ000001'."""
    prefix = get_exchange_prefix(symbol.strip())
    return f"{prefix}{symbol.strip()}"


def get_market_code(symbol: str) -> str:
    """Return the lowercase market code ('sh' or 'sz') for fund flow APIs."""
    return get_exchange_prefix(symbol).lower()
