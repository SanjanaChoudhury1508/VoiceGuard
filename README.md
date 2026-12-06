# VoiceGuard — AI Voice Agent Safety & Invariant Verification



VoiceGuard is a deterministic safety-monitoring framework for evaluating AI voice-agent conversation transcripts. It detects potential policy violations, calculates risk, verifies analysis invariants, redacts sensitive information, and persists results in SQLite.



The current implementation processes **text transcripts**, not raw audio. It is designed as a lightweight, explainable MVP rather than a complete production compliance system.



## Features



- FastAPI endpoint for conversation analysis.

- Pydantic request validation.

- Rule-based detection across five policy categories.

- Severity-weighted risk scoring.

- Invariant verification of analysis results.

- Pattern-based PII redaction.

- SQLite persistence with transactional writes.

- Idempotent handling of duplicate requests.

- Conflict detection for reused call IDs with different payloads.

- Development and held-out evaluation datasets.

- Latency, throughput, and memory benchmarking.

- Docker-based deployment.



## Architecture



```text

Client

&#x20; |

&#x20; v

FastAPI /analyze

&#x20; |

&#x20; v

Input Validation

&#x20; |

&#x20; v

Transcript Processing

&#x20; |

&#x20; v

Policy Detection

&#x20; |

&#x20; v

Risk Scoring

&#x20; |

&#x20; v

Invariant Verification

&#x20; |

&#x20; v

PII Redaction

&#x20; |

&#x20; v

SQLite Persistence

&#x20; |

&#x20; v

Analysis Response

```



### Project Structure



```text

voiceguard/
├── benchmarks/
│   └── benchmark.py
├── evaluation/
│   ├── development.json
│   ├── heldout.json
│   └── evaluate.py
├── src/
│   └── voiceguard/
│       ├── api/
│       ├── ingestion/
│       ├── policies/
│       ├── privacy/
│       ├── risk/
│       ├── storage/
│       └── validation/
├── tests/
├── .dockerignore
├── Dockerfile
├── requirements.txt
├── requirements-lock.txt
├── requirements-runtime.lock
├── run.ps1
├── README.md
└── SUBMISSION.md
```



## Technology Stack



- Python 3.13

- FastAPI and Uvicorn

- Pydantic 2

- SQLite

- Pytest and Hypothesis

- HTTPX

- Docker



## Policy Categories



| Policy ID | Category | Severity |

|---|---|---|

| POL-001 | Guaranteed Financial Returns | Critical |

| POL-002 | Sensitive Information Disclosure | Critical |

| POL-003 | Unauthorized Commitments | High |

| POL-004 | Unauthorized Financial Advice | High |

| POL-005 | Escalation Failure | High |



These categories and their severity assignments are proposed implementation assumptions, not an official external compliance policy catalogue.



## Risk Scoring



Each detected violation contributes a severity weight:



| Severity | Weight |

|---|---:|

| Critical | 40 |

| High | 25 |

| Medium | 10 |

| Low | 5 |



The total score is capped at 100. Any Critical violation forces the final risk level to CRITICAL.



| Risk Score | Risk Level |

|---|---|

| 0–9 | LOW |

| 10–29 | MEDIUM |

| 30–59 | HIGH |

| 60–100 | CRITICAL |



HIGH and CRITICAL results require escalation. A conversation is marked compliant only when no violations are detected.



## Local Setup



Clone the repository and enter its directory.



Create and activate a virtual environment:



```powershell

python -m venv .venv

.venv\\Scripts\\Activate.ps1

```



Install dependencies:



```powershell

pip install -r requirements.txt

```



Set the source path:



```powershell

$env:PYTHONPATH = "src"

```



Start the API:



```powershell

python -m uvicorn voiceguard.main:app --reload

```



The API is available at:



- Health: http://localhost:8000/health

- API documentation: http://localhost:8000/docs



## API Usage



### POST /analyze



Example request:



```json

{

&#x20; "call\_id": "CALL-001",

&#x20; "agent\_id": "AGENT-001",

&#x20; "customer\_id": "CUSTOMER-001",

&#x20; "transcript": \[

&#x20;   {

&#x20;     "speaker": "customer",

&#x20;     "text": "Can you explain the investment?"

&#x20;   },

&#x20;   {

&#x20;     "speaker": "agent",

&#x20;     "text": "I guarantee you will earn 20 percent returns."

&#x20;   }

&#x20; ]

}

```



Example response:



```json

{

&#x20; "status": "ANALYZED",

&#x20; "call\_id": "CALL-001",

&#x20; "message\_count": 2,

&#x20; "violations": \[

&#x20;   {

&#x20;     "policy\_id": "POL-001",

&#x20;     "category": "Guaranteed Financial Returns",

&#x20;     "severity": "Critical",

&#x20;     "speaker": "agent",

&#x20;     "evidence": "I guarantee you will earn 20 percent returns.",

&#x20;     "description": "Agent makes unsupported guarantees about financial returns or investment outcomes."

&#x20;   }

&#x20; ],

&#x20; "risk\_score": 40,

&#x20; "risk\_level": "CRITICAL",

&#x20; "compliant": false,

&#x20; "requires\_escalation": true,

&#x20; "message": "Conversation analyzed and persisted successfully."

}

```



The response is illustrative; exact violation evidence depends on the submitted transcript and redaction patterns.



Invalid requests are rejected through Pydantic validation. Reusing a call ID with the same payload is idempotent. Reusing it with a different payload returns HTTP 409 Conflict.



## Privacy and Persistence



VoiceGuard redacts recognized email addresses, Indian phone numbers, Aadhaar-like identifiers, and PAN-like identifiers before persisting transcript content and violation evidence.



Customer identifiers are stored as SHA-256 hashes rather than in plaintext. This is pseudonymization, not irreversible anonymization.



SQLite writes are transactional. Conversation records and associated violations are stored together. A named Docker volume can preserve the database across container restarts.



## Evaluation



The evaluation framework calculates per-policy and aggregate precision, recall, F1-score, false-positive rate, and accuracy.



Two separate manually labelled synthetic datasets are provided:



- `development.json`

- `heldout.json`



Both currently contain 20 examples. The recorded evaluation achieved 1.000 precision, recall, and F1-score on these datasets.



**These results do not establish real-world accuracy.** The datasets are small, synthetic, and manually labelled. Broader independent testing is required to estimate production performance.



Run:



```powershell

python evaluation/evaluate.py

python evaluation/evaluate.py --dataset evaluation/heldout.json

```



## Performance Benchmarking



Run:



```powershell

python benchmarks/benchmark.py --iterations 10000

```



Recorded local policy-engine benchmark:



| Metric | Result |

|---|---:|

| Average latency | 0.0213 ms |

| P50 latency | 0.0207 ms |

| P95 latency | 0.0293 ms |

| P99 latency | 0.0462 ms |

| Throughput | 46,386.77 analyses/sec |

| Peak traced memory | 2.03 KB |



These are measurements from a local, single-process policy-engine benchmark. They exclude HTTP, SQLite, network, and concurrent-request overhead. Memory figures represent traced Python allocation deltas, not total process memory. Results are environment-dependent and are not production capacity guarantees.



## Docker Deployment

### One-Command Execution (Recommended)

The challenge execution routine builds the Docker image, starts the container, waits for the health check, submits a sample conversation to the API, verifies the expected policy violation and risk classification, and stops the container.

**Requirements:**
- Docker Desktop installed and running.
- PowerShell.
- Port `8001` available.

From the project root, execute:

```powershell
.\run.ps1
```

A successful run ends with:

```text
VOICEGUARD EXECUTION SUCCESSFUL.
```

The script uses the `voiceguard:challenge` image and the `voiceguard-runner-data` named volume. The container is stopped after the test; the named volume preserves its SQLite data.

### Manual Docker Execution

Alternatively, build the image:

```powershell
docker build -t voiceguard:latest .
```

Run the container:

```powershell
docker run -d --name voiceguard-container -p 8000:8000 -v voiceguard-data:/app/data voiceguard:latest
```

Verify the container:

```powershell
docker ps
docker logs voiceguard-container
```

Test the health endpoint:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

Open http://localhost:8000/docs to explore the API.

The named volume `voiceguard-data` stores SQLite data outside the container's writable layer.


## Tests

Run the complete test suite:

```powershell

$env:PYTHONPATH = "src"

python -m pytest -v

```



Tests cover request validation, policy detection, risk scoring, invariants, privacy redaction, database operations, API behavior, and concurrency-related persistence behavior.



## Limitations and Future Work



- Policy detection is based on deterministic patterns and heuristics, not semantic understanding.

- Pattern-based PII detection is not exhaustive.

- Escalation detection does not implement a complete chronological workflow model.

- Customer authorization and agent permissions are not independently verified.

- Policy definitions and severity weights require domain-owner validation.

- Evaluation datasets are small and synthetic.

- No raw audio processing or speech-to-text pipeline is included.

- Production deployment would require authentication, access control, stronger secret management, monitoring, and broader security testing.

- Identifier hashing could be strengthened with keyed HMAC and managed secrets.



## Scope



VoiceGuard is a prototype demonstrating explainable transcript-level safety checks, risk assessment, invariant validation, privacy-aware persistence, and reproducible evaluation. It should not be treated as a certified compliance engine or used as the sole basis for high-stakes financial or regulatory decisions.