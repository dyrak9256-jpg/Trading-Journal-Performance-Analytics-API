from decimal import Decimal


def calculate_net_pnl(gross_pnl: Decimal, commission: Decimal) -> Decimal:
    return gross_pnl - commission


def validate_broker(broker: str) -> bool:
    allowed_brokers = {"BINANCE", "BYBIT", "MT4", "MT5"}
    return broker.upper() in allowed_brokers


def validate_timeframe(timeframe: str) -> bool:
    allowed_timeframes = {"M1", "M5", "M15", "H1", "H4", "D1"}
    return timeframe.upper() in allowed_timeframes


def validate_direction(direction: str) -> bool:
    allowed_directions = {"LONG", "SHORT"}
    return direction.upper() in allowed_directions