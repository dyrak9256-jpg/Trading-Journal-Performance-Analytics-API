# app/services/__init__.py
from app.services.auth_service import register_user, authenticate_user
from app.services.account_service import create_account, get_user_accounts, get_account_by_id, update_account, delete_account
from app.services.strategy_service import create_strategy, get_user_strategies, get_strategy_by_id, update_strategy, delete_strategy
from app.services.trade_service import create_trade, get_trades, get_trade_by_id, update_trade, delete_trade, bulk_create_trades
from app.services.parsers import ParserFactory
from app.services.analytics_engine import calculate_analytics

__all__ = [
    "register_user", "authenticate_user",
    "create_account", "get_user_accounts", "get_account_by_id", "update_account", "delete_account",
    "create_strategy", "get_user_strategies", "get_strategy_by_id", "update_strategy", "delete_strategy",
    "create_trade", "get_trades", "get_trade_by_id", "update_trade", "delete_trade", "bulk_create_trades",
    "ParserFactory",
    "calculate_analytics"
]