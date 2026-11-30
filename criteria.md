# Unit 9 acceptance criteria — FitFindr HTTP service

These criteria test the HTTP extension and its instrumentation, not the
upstream model's fashion judgment. Each request is exercised three times with
the Flask test client; model responses are stubbed where a model call would
otherwise make the test non-repeatable or require a private API key.

## 1. Health endpoint

For three `GET /health` requests, the service returns HTTP 200 and JSON
`{"status":"ok"}` every time (3/3).

**Why this target:** A host's health check must distinguish a live process from
a dead one without spending a model request. The exact status and body make
the check reproducible.

## 2. Invalid query rejection

For three `POST /ask` requests with a missing or whitespace-only `query`, the
service returns HTTP 400 and a JSON `error` field every time (3/3).

**Why this target:** Empty input should fail before entering `run_agent`; an
invalid request must not consume model quota or look like a successful run.

## 3. Successful request forwarding

For three valid `POST /ask` requests, the trimmed query reaches
`agent.run_agent`, and its returned session is passed back as JSON with HTTP
200 every time (3/3).

**Why this target:** The HTTP layer is an adapter to the existing agent, not a
second implementation. Preserving its session response avoids divergence
between CLI and service behavior.

## 4. Request instrumentation

Across three health requests, each emitted JSON log entry contains a UTC
`timestamp`, `method`, `path`, `input`, `output`, and non-negative
`duration_ms`; all three entries are parseable and carry the expected route
and response status (3/3).

**Why this target:** Without input, output, and duration together, a slow or
incorrect deployed request cannot be reconstructed. This small, non-model path
also verifies instrumentation independently of model variability.

## 5. Agent failure handling

For three valid requests where `run_agent` raises, the HTTP service returns
500 with a JSON `error`, and each corresponding log entry records status 500
and the error outcome (3/3).

**Why this target:** A model or tool failure must not be reported as a
successful result. Recording the failure gives the operator evidence that
would otherwise disappear behind an HTTP response.
