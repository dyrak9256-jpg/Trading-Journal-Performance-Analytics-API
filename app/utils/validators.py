# app/utils/validators.py
from decimal import Decimal


def calculate_net_pnl(gross_pnl: Decimal, commission: Decimal) -> Decimal:
    return gross_pnl - commission