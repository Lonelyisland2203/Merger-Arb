# Deal Monitor

## Imports
@claude/architecture.md
@claude/factor_definitions.md
@claude/archetype_priors.md
@claude/prompts/merger_arb_v2.md

## Architecture Constraints
1. Stateless prompt remains canonical. Codebase wraps the prompt; never replaces its math.
2. Synthesizer LLM call MUST output schema-validated JSON. Reject + retry on schema violation. Max 3 retries.
3. Every factor score MUST have evidence_source + evidence_date in DB. Null source = score must be 0.
4. Recommendations require confidence != "wide". Hard-coded check.
5. Half-Kelly cap at 5% portfolio per deal. Hard-coded.
6. P_factor < 0.60 -> recommendation = "pass" regardless of EV. Hard-coded.
7. Alerts fire on |Delta p_factor| > 5pp OR archetype downgrade OR new regulator action.
8. Calibration recomputed weekly. If Brier skill < 0 for any archetype after N=20 resolved deals, flag for prior recalibration.
9. Read-only dashboard. No trade execution from this system. Ever.
10. Credentials in .env only. Never hardcoded. Never logged. Never in commits.
11. EDGAR rate limit: 8 req/s safety margin (10 is the cap). User-Agent header mandatory.
12. All external HTTP calls wrapped in tenacity retry with exponential backoff.
13. Each LangGraph thread_id = one deal_id/run_id pair. Checkpointer = SqliteSaver.

## Workflow
- `deal-monitor add` to register a deal
- `deal-monitor run` to trigger one-off analysis
- `deal-monitor serve` to start API + scheduler
- `deal-monitor report` to emit the markdown report with calibration JSON
- `deal-monitor calibrate` to compute Brier across resolved deals
