---
status: accepted
date: 2026-12-31
---

# V2: one Python service, with the maqam catalogue in a file

V1 ends at commit `6bffafc`. It was a portfolio project: a React frontend, a FastAPI analyzer, and a Spring Boot service handing the analyzer 19 fixed rows from a hosted Postgres. V2 stays in the portfolio but aims to be a complete product that names the maqam of any recording: recitation, singing or instrument.

## Decisions

- **Remove the Java service and the hosted database.** The analyzer read them once at startup and the frontend never called them. The rows could not say where an upper jins starts, and adding a maqam meant manual SQL.
- **Keep the catalogue in one versioned file** next to the analyzer, so adding a maqam is a reviewed change with a benchmark score.
- **Put identification behind one interface**, `identify(recording) → identification`. HTTP, the benchmark and the tests all go through it.
- **Bring a database back only with user feedback**, as a Postgres container on the same server. Recordings and corrections are data that grows; the catalogue is not.
- **Accept a detection change only with a benchmark score on real recordings.** A prototype that got 85% on synthetic clips got 58–63% on real ones.

## Considered options

- **Keep Java as a portfolio piece.** Rejected: a service that only passes rows through shows less than a working product.
- **Move the database to a local container now.** Rejected: it adds backups to maintain and changes nothing in detection.

## Consequences

- The analyzer must stop calling the Java service before that service is removed.
- `/api/*` and the Swagger page disappear.
- V1's backend stays readable in git history.
