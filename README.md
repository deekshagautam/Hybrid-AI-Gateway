# Hybrid AI Gateway

[![Hybrid AI Gateway CI](https://github.com/deekshagautam/Hybrid-AI-Gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/deekshagautam/Hybrid-AI-Gateway/actions/workflows/ci.yml)

A policy-driven AI inference gateway that routes requests between a local LLM and a cloud LLM based on data sensitivity, task type, request complexity, provider availability, response validity, and configurable routing rules.

The system demonstrates a hybrid inference architecture in which local and cloud models are treated as separate execution tiers with different trust, capability, latency, and cost characteristics.

## Runtime

| Layer | Technology |
|---|---|
| API | FastAPI |
| Local inference | Ollama |
| Local model | Gemma 3 4B |
| Cloud inference | Groq |
| Cloud model | GPT-OSS 120B |
| Configuration | Pydantic Settings |
| Routing policy | YAML |
| Validation | Deterministic Python validation |
| Testing | Pytest |
| Packaging | Docker |
| CI | GitHub Actions |
| Runtime | Python 3.12 |

Current verification status:

```text
Automated tests:        106 passing
End-to-end evaluation:  7 / 7 passing
Docker execution:       Verified
GitHub Actions CI:      Passing
```

---

# 1. Problem Statement

Local and cloud LLM execution environments have different characteristics.

Local inference provides:

```text
+ data locality
+ offline capability
+ direct infrastructure control
+ no per-request model API charge

- smaller model capacity
- lower reasoning reliability
- host-resource dependency
```

Cloud inference provides:

```text
+ access to larger models
+ stronger reasoning
+ stronger structured-output reliability
+ high provider-side throughput

- external data transfer
- provider dependency
- API cost
- additional trust boundary
```

A production AI application should not choose between these execution environments solely by model preference.

The gateway therefore makes inference placement a **policy decision**.

---

# 2. Architecture

```text
                              Client
                                |
                                v
                      +-------------------+
                      |   FastAPI Layer   |
                      |-------------------|
                      | Auth              |
                      | Request limits    |
                      | Schema validation |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |  Privacy Analysis |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      | Task Classifier   |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      | Complexity Engine |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      | Policy Router     |
                      +---------+---------+
                           /         \
                          /           \
                         v             v
               +--------------+   +--------------+
               | LOCAL        |   | CLOUD        |
               |--------------|   |--------------|
               | Ollama       |   | Groq API     |
               | Gemma 3 4B   |   | GPT-OSS 120B|
               +------+-------+   +------+-------+
                      \                  /
                       \                /
                        v              v
                     +--------------------+
                     | Response Validation|
                     +---------+----------+
                               |
                               v
                     +--------------------+
                     | Fallback Decision  |
                     +---------+----------+
                               |
                               v
                     +--------------------+
                     | Metrics + Response |
                     +--------------------+
```

The routing and privacy stages execute before a cloud provider call is permitted.

---

# 3. Request Processing Pipeline

A request follows the following sequence:

```text
1. HTTP request received
2. Request-size validation
3. API-key authentication
4. Pydantic request validation
5. Privacy classification
6. Task classification
7. Complexity estimation
8. Routing policy evaluation
9. Provider execution
10. Response validation
11. Optional policy-safe fallback
12. Privacy-safe metrics recording
13. Controlled API response
```

The execution pipeline intentionally separates:

```text
security decision
        ↓
routing decision
        ↓
provider execution
```

A provider capability preference cannot override a security decision.

---

# 4. Privacy Model

The gateway currently defines four classifications:

| Level | Cloud Eligible |
|---|---:|
| `PUBLIC` | Yes |
| `INTERNAL` | No |
| `CONFIDENTIAL` | No |
| `RESTRICTED` | No |

Only `PUBLIC` requests may cross the cloud trust boundary.

## Sensitive-data detection

The local privacy layer detects categories including:

```text
email
phone number
API key
password / secret
access token
customer ID
employee ID
account number
credit-card-like number
classification marker
```

The privacy layer returns metadata such as:

```json
{
  "privacy_level": "CONFIDENTIAL",
  "cloud_allowed": false,
  "detected_types": [
    "customer_id"
  ]
}
```

Raw sensitive values are not included in privacy metadata.

## Anti-downgrade rule

The effective classification is always the stricter of:

```text
caller-declared classification
detected sensitive-data classification
explicit classification markers
```

Example:

```text
Caller:
PUBLIC

Request:
password: example-value

Detected:
RESTRICTED

Effective:
RESTRICTED
```

The caller can increase sensitivity but cannot reduce detected sensitivity.

## Fail-closed privacy behavior

Privacy acts as a hard security gate.

```text
CONFIDENTIAL request
        |
        v
LOCAL selected
        |
        v
Local provider unavailable
        |
        v
Cloud fallback considered
        |
        v
DENIED
```

Provider failure never weakens the privacy boundary.

This behavior is verified by automated and end-to-end tests.

---

# 5. Routing Engine

The routing engine combines:

```text
privacy classification
task classification
complexity score
special capability signals
externalized routing policy
```

Routing precedence:

```text
1. Privacy hard gate
2. Special routing signals
3. Reasoning threshold
4. General complexity threshold
5. Task-specific preference
6. Default route
```

Privacy always has highest precedence.

## Current routing policy

Routing policy is externalized in:

```text
config/routing_policy.yaml
```

Current policy:

```yaml
version: 1

default_route: LOCAL

task_rules:
  STRUCTURED_OUTPUT:
    preferred_route: CLOUD

  EXTRACTION:
    preferred_route: LOCAL

  GROUNDED_QA:
    preferred_route: LOCAL

  SUMMARIZATION:
    preferred_route: LOCAL

  CALCULATION:
    preferred_route: LOCAL

  GENERAL:
    preferred_route: LOCAL

reasoning:
  preferred_route: CLOUD
  cloud_min_complexity_score: 3

complexity:
  cloud_min_score: 4

signal_rules:
  multi_step_numeric_reasoning:
    preferred_route: CLOUD
```

This allows routing behavior to be modified independently of routing code.

---

# 6. Task Classification

Requests are deterministically classified into:

```text
GENERAL
SUMMARIZATION
EXTRACTION
GROUNDED_QA
CALCULATION
REASONING
STRUCTURED_OUTPUT
```

Task classification is performed locally.

No cloud model is used to determine whether data is allowed to go to the cloud.

This avoids creating a circular security dependency.

---

# 7. Complexity Estimation

The complexity engine produces:

```text
complexity_score
complexity_level
detected_signals
reasoning metadata
```

Levels:

```text
LOW
MEDIUM
HIGH
```

Signals include:

```text
multi-step reasoning
multiple constraints
long request
very long request
multiple questions
reasoning requirement
multi-step numerical reasoning
```

Complexity is used as a routing input rather than as a privacy decision.

---

# 8. Model Providers

## Local provider

```text
Provider: Ollama
Model:    gemma3:4b
```

Local inference uses an explicit configurable timeout.

The Ollama host is also configurable so the same application can operate:

```text
directly on the host
or
inside Docker
```

Default:

```text
http://localhost:11434
```

Docker on macOS:

```text
http://host.docker.internal:11434
```

## Cloud provider

```text
Provider: Groq
Model:    openai/gpt-oss-120b
```

Cloud execution uses:

```text
explicit timeout
bounded retry count
safe provider exception mapping
token accounting
latency measurement
```

A missing cloud credential does not crash application import.

Instead, cloud execution returns a controlled configuration failure.

---

# 9. Provider Failure Handling

Provider-specific exceptions are converted to stable internal error codes.

## Local

```text
LOCAL_TIMEOUT
LOCAL_UNAVAILABLE
LOCAL_MODEL_ERROR
LOCAL_ERROR
```

## Cloud

```text
CLOUD_NOT_CONFIGURED
CLOUD_TIMEOUT
CLOUD_UNAVAILABLE
CLOUD_RATE_LIMITED
CLOUD_AUTH_ERROR
CLOUD_PROVIDER_ERROR
CLOUD_ERROR
```

The public application does not return raw stack traces or raw provider exception text.

This prevents accidental disclosure of:

```text
provider internals
network information
credentials
implementation details
```

---

# 10. Response Validation

Provider success is not automatically treated as application success.

Responses pass through a separate validation layer.

For structured-output requests, the validator distinguishes:

```text
strict JSON
recoverable JSON
invalid output
```

Example model response:

````text
```json
{"names":["Alice","Bob"]}
```