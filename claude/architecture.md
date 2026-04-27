# Architecture

Deal Monitor ingests user-provided active M&A deals, runs data agents against primary
sources, calls a schema-validated Claude synthesizer, applies math/calibration logic, and
persists all results to SQLite. A read-only FastAPI service and React dashboard expose the
state. A markdown report renderer preserves the canonical analyst prompt contract.

## Constraints

- No deal discovery.
- No trade execution.
- Every non-zero factor score needs evidence source and evidence date.
- Recommendations require confidence other than `wide`.
- Half-Kelly is capped at 5% per deal.
- Alerts fire on probability movement, archetype changes, recommendation changes, and key events.
