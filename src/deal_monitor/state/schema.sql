PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS deals (
    deal_id TEXT PRIMARY KEY,
    target_ticker TEXT NOT NULL,
    acquirer_ticker TEXT,
    target_name TEXT,
    acquirer_name TEXT,
    target_cik TEXT,
    acquirer_cik TEXT,
    archetype TEXT NOT NULL,
    structure TEXT NOT NULL CHECK (structure IN ('cash', 'stock', 'mixed')),
    cash_consideration REAL,
    exchange_ratio REAL,
    announce_date DATE NOT NULL,
    expected_close DATE,
    outside_date DATE,
    unaffected_price REAL NOT NULL,
    termination_fee REAL,
    reverse_termination_fee REAL,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'closed', 'broken', 'terminated')),
    outcome_date DATE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_deals_status ON deals(status);
CREATE INDEX IF NOT EXISTS idx_deals_target ON deals(target_ticker);

CREATE TABLE IF NOT EXISTS predictions (
    run_id TEXT NOT NULL,
    deal_id TEXT NOT NULL,
    run_ts TIMESTAMP NOT NULL,
    target_price REAL,
    acquirer_price REAL,
    gross_spread REAL,
    net_spread REAL,
    annualized_irr REAL,
    upside REAL,
    downside REAL,
    p_market REAL,
    p_options REAL,
    p_factor REAL,
    p5 REAL,
    p95 REAL,
    edge_pp REAL,
    confidence TEXT CHECK (confidence IN ('tight', 'medium', 'wide')),
    ev_per_share REAL,
    annualized_ev REAL,
    recommendation TEXT CHECK (recommendation IN ('long', 'short', 'pass')),
    archetype TEXT,
    archetype_prior REAL,
    total_log_odds_adjustment REAL,
    days_remaining INTEGER,
    PRIMARY KEY (run_id, deal_id),
    FOREIGN KEY (deal_id) REFERENCES deals(deal_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_predictions_deal_ts ON predictions(deal_id, run_ts DESC);

CREATE TABLE IF NOT EXISTS factor_scores (
    run_id TEXT NOT NULL,
    deal_id TEXT NOT NULL,
    factor_name TEXT NOT NULL,
    score REAL NOT NULL,
    weight_cap REAL NOT NULL,
    evidence_source TEXT,
    evidence_date DATE,
    evidence_summary TEXT,
    PRIMARY KEY (run_id, deal_id, factor_name),
    FOREIGN KEY (run_id, deal_id) REFERENCES predictions(run_id, deal_id) ON DELETE CASCADE,
    CHECK (
        score = 0.0
        OR (evidence_source IS NOT NULL AND evidence_date IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS evidence (
    evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
    deal_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('edgar', 'ftc', 'doj', 'ec', 'news', 'options', 'macro', 'manual')),
    source_url TEXT,
    pulled_ts TIMESTAMP NOT NULL,
    content_hash TEXT NOT NULL,
    raw_content TEXT,
    UNIQUE (deal_id, content_hash)
);

CREATE INDEX IF NOT EXISTS idx_evidence_deal ON evidence(deal_id, pulled_ts DESC);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    deal_id TEXT NOT NULL,
    fired_ts TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    alert_type TEXT NOT NULL CHECK (alert_type IN ('prob_move', 'new_filing', 'regulator_action', 'timeline_breach', 'archetype_downgrade', 'recommendation_change')),
    severity TEXT NOT NULL CHECK (severity IN ('info', 'warn', 'critical')),
    payload TEXT NOT NULL,
    acknowledged INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (deal_id) REFERENCES deals(deal_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_alerts_deal ON alerts(deal_id, fired_ts DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_unack ON alerts(acknowledged, fired_ts DESC);

CREATE TABLE IF NOT EXISTS calibration_runs (
    calibration_date DATE NOT NULL,
    archetype TEXT NOT NULL,
    n_resolved INTEGER NOT NULL,
    brier_score REAL NOT NULL,
    brier_skill_score REAL,
    reliability_data TEXT NOT NULL,
    PRIMARY KEY (calibration_date, archetype)
);

CREATE TABLE IF NOT EXISTS run_log (
    run_id TEXT PRIMARY KEY,
    started_ts TIMESTAMP NOT NULL,
    completed_ts TIMESTAMP,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'failed', 'partial')),
    n_deals INTEGER,
    error TEXT,
    triggered_by TEXT NOT NULL CHECK (triggered_by IN ('schedule', 'manual', 'api'))
);
