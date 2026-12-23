# Архитектура

```mermaid
flowchart LR
 UI[Browser] --> API[FastAPI]
 API --> FIFO[FIFO analytics]
 FIFO --> DB[(SQLite)]
 Ozon[Ozon API adapter later] -.-> DB
 WB[Wildberries API adapter later] -.-> DB
```

Entities: products (PK id), receipts (FK product), sales (FK product), marketplace_ids (FK product; differing marketplace IDs). Purchases create chronological cost-lots; sales consume oldest stock. Revenue, direct expenses and FIFO cost form profit and margin. Backdated events trigger full recalculation in this MVP.

## Development to production
- Adapters Ozon/WB: poll with cursor pagination, rate limits, retries/backoff and reconciliation.
- Deduplicate by marketplace event ID; preserve raw versions and reprocess after retroactive correction.
- 40-second report: EXPLAIN, index strategy, profiling, pre-aggregated data, incremental FIFO snapshots.
- Stability: pytest + integration tests and migration tests in CI; backups and tested restore; rollback and independent reconciliation of financial totals.
- AI: use for coding and architecture proposals, but independently validate calculations and tests.
- Improvements: explicit returns and reversals; audit trail/RBAC; marketplace data-completeness reconciliation; historical cost snapshots and status handling.

## MVP limits
No real API calls, returns, roles or versioned corrections. Integer rubles only for supplied dataset, production needs Decimal/kopecks and currencies. Same-day receipts are consumed before sales. Date filtering affects sales analytics; inventory always reflects all events. Data rows assume year 2026 (year not specified in assignment).
