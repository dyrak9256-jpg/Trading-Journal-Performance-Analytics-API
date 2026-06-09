# Trading Journal & Performance Analytics API

High-performance async REST API for trade journaling and analytics built with FastAPI, SQLAlchemy 2.0, and PostgreSQL.

## Features

-  Fully asynchronous architecture (FastAPI + asyncpg)
-  Multi-tenancy with strict access control
-  Advanced analytics engine (Pandas/NumPy)
-  CSV import from multiple brokers (Binance, Bybit)
-  Production-ready Docker setup
-  Comprehensive test coverage (80%+)

## Tech Stack

- **Framework:** FastAPI 0.109.0
- **Database:** PostgreSQL 15 (asyncpg driver)
- **ORM:** SQLAlchemy 2.0 (async)
- **Analytics:** Pandas 2.1.4, NumPy 1.26.3
- **Auth:** JWT (python-jose)
- **Testing:** pytest, pytest-asyncio, httpx

## Quick Start

### 1. Generate SECRET_KEY

```bash
python app/config.py