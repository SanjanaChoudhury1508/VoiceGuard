# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Sanjana Choudhury\
**Institution & Roll Identifier:** VIT-AP University | 23BCE8089\
**GitHub Repository Link:** https://github.com/SanjanaChoudhury1508/VoiceGuard\
**Target Commit Hash:** 3b18726da4f8f34570db8b9cf37dc1b18f670178

## 1. Problem Definition

Autonomous voice agents can generate unsafe financial claims, disclose sensitive information, make unauthorized commitments, or fail to escalate critical situations. VoiceGuard addresses the need for deterministic, auditable validation of conversation transcripts through policy detection, risk assessment, invariant verification, and privacy-aware persistence.

The current MVP processes text transcripts rather than raw audio and is not yet validated for 100,000 daily calls.

## 2. Solution Approach with Use Case

1. A client submits a conversation using the FastAPI `/analyze` endpoint.
2. Pydantic validates the request structure and transcript messages.
3. A deterministic policy engine evaluates transcript messages for policy violations, including unsafe agent behavior.
4. Detected violations are passed to a severity-weighted risk scorer.
5. An invariant verifier checks consistency between violations and risk results.
6. Sensitive information is redacted before persistence.
7. SQLite stores the analysis transactionally, and the API returns the result.

The deterministic approach was chosen over an LLM-dependent decision pipeline to improve explainability, reproducibility, and predictable execution. Its trade-off is reduced semantic understanding and potential false positives or false negatives.

## 3. User Interface Design

A graphical interface is outside the MVP scope. FastAPI provides an HTTP interface, with interactive API exploration through Swagger UI at `/docs`.

## 4. System Architecture & Technical Approach

The implementation uses Python 3.13, FastAPI, Pydantic, SQLite, and regular-expression-based policy rules.

Five policies cover guaranteed financial returns, sensitive information disclosure, unauthorized commitments, unauthorized financial advice, and escalation failure.

Risk is calculated by summing severity weights: Critical = 40, High = 25, Medium = 10, Low = 5. The score is capped at 100; any Critical violation forces CRITICAL risk. Scores map to LOW (0–9), MEDIUM (10–29), HIGH (30–59), and CRITICAL (60–100). HIGH and CRITICAL require escalation.

SQLite transactions preserve conversation and violation consistency. SHA-256 hashes are used for customer identifiers; this is pseudonymization, not irreversible anonymization.

## 5. Invariants, Concurrency & Edge Conditions

The verifier checks policy IDs, severity values, score bounds, recomputed risk consistency, escalation requirements, and compliance status.

Persistence uses transactional writes and `BEGIN IMMEDIATE` to serialize competing writers. Repeated submissions with the same call ID and payload are idempotent; reuse with a different payload returns HTTP 409.

Automated tests cover validation, policy detection, redaction, risk boundaries, invariant failures, persistence, duplicate requests, and concurrency-related behavior.

## 6. Empirical Benchmarks & Performance Metrics

Two separate manually labelled synthetic datasets contain 20 development and 20 held-out examples. Both currently report precision, recall, and F1-score of 1.000. These small datasets do not establish real-world accuracy.

A local policy-engine benchmark (10,000 iterations) recorded:

- Average latency: 0.0332 ms
- P50: 0.0289 ms
- P95: 0.0617 ms
- P99: 0.0931 ms
- Throughput: 29,719.40 analyses/sec
- Peak traced Python allocation delta: 2.03 KB
- Current traced Python allocation delta: 0.03 KB

These measurements cover the policy engine only, on a local single-process run. They exclude HTTP, SQLite, network, and concurrent-request overhead. Hardware specifications were not recorded; these are not end-to-end capacity measurements.

Environment: Windows PowerShell, Python 3.13.4.

## 7. Trade-Off Analysis & Scalability Limits

SQLite provides simple, reliable transactional persistence but serializes writers. Regex-based detection is lightweight and explainable but cannot reliably interpret every conversational context. Synchronous request processing and pattern-based PII detection are additional limitations.

At 10× workload, likely bottlenecks include serialized database writes, request-processing overhead, and policy evaluation. The proposed next steps are load testing, profiling, database connection management, migration to PostgreSQL where write concurrency requires it, and horizontal API scaling. These improvements remain unimplemented and require benchmarking.

## 8. AI Assistance Audit Log (Mandatory)

ChatGPT (GPT-6) was used for architecture planning, implementation guidance, debugging, test design, and documentation.

One issue occurred in an initial benchmark implementation: memory measurement retained all latency samples, causing measured memory usage to increase with iteration count. The issue was identified by comparing runs at different iteration counts. The benchmark was corrected into separate latency and memory passes, with the memory pass no longer retaining latency samples.

All implementation behavior and benchmark outputs were checked through local execution and tests.

No other AI assistants or AI coding tools were used in this project.
