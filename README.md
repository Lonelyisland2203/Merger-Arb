# Deal Monitor

Agentic merger arbitrage deal monitor with persistent state, scheduled monitoring,
calibration tracking, and a read-only dashboard.

## Quick Start

```bash
pip install -e ".[dev]"
cp .env.example .env
deal-monitor init-db
deal-monitor serve
```

The system monitors only deals supplied by the user. It does not discover deals or
execute trades.
