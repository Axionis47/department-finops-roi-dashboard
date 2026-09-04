# Department-Level FinOps & ROI Dashboard

Build a telemetry pipeline and dashboard that attribute AI costs and measured time savings to customer departments.

- Capture department, request ID, usage category, model, token counts, and provider or internal charges. Deduplicate events and resolve rates by effective date.
- Aggregate observed spend separately from modeled labor savings. Expose the time baseline, labor rate, currency, and ROI formula.
- Support department and date filters. Verify attribution, duplicate handling, rate changes, and totals against a hand-calculated sample.

## Required architecture

Use hexagonal architecture (ports and adapters). Keep policy in the domain and coordinate use cases in the application. Keep external I/O in adapters. Dependencies point toward the domain.

Keep rate resolution, cost attribution, and ROI calculations in the domain. Expose ingestion and reporting use cases. Wire event inputs and dashboard queries through inbound adapters and keep telemetry storage in an outbound adapter.

## Test data

Use the FinOps Foundation FOCUS sample billing data to check cost import. Generate model usage events for three departments and pair them with a versioned rate table and synthetic time measurements with hand-calculated totals. Include duplicate events and a rate change within the reporting period. [FOCUS sample data](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data), [OpenTelemetry GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)

## Repository demos

Use synthetic fixtures. Keep credentials and customer data out of version control. Record which checks ran and which integrations require a live environment.
