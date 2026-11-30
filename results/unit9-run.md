# Unit 9 run record

- Command: `.venv/bin/python test_unit9.py`
- Runtime: Python 3.12; Flask test client; no model/API calls.
- Each criterion: three trials. `run_agent` is stubbed for success/failure cases.
- Logs: JSON request records emitted by `serve.py::log_request`.

| Criterion | Target | Try 1 | Try 2 | Try 3 | Verdict |
|---|---|---|---|---|---|
| 1. Health endpoint | 3/3 | PASS | PASS | PASS | MET |
| 2. Invalid query rejection | 3/3 | PASS | PASS | PASS | MET |
| 3. Successful request forwarding | 3/3 | PASS | PASS | PASS | MET |
| 4. Request instrumentation | 3/3 | PASS | PASS | PASS | MET |
| 5. Agent failure handling | 3/3 | PASS | PASS | PASS | MET |

## Criterion 1: Health endpoint

Produced by `serve.py::health`; test input: GET /health.

- Trial 1: `HTTP 200 {"status":"ok"}`
- Trial 2: `HTTP 200 {"status":"ok"}`
- Trial 3: `HTTP 200 {"status":"ok"}`

## Criterion 2: Invalid query rejection

Produced by `serve.py::ask`; test input: POST /ask with missing or blank query.

- Trial 1: `HTTP 400 {"error":"Send JSON with a 'query' field, e.g. {\"query\": \"vintage graphic tee under $30\"}"}`
- Trial 2: `HTTP 400 {"error":"Send JSON with a 'query' field, e.g. {\"query\": \"vintage graphic tee under $30\"}"}`
- Trial 3: `HTTP 400 {"error":"Send JSON with a 'query' field, e.g. {\"query\": \"vintage graphic tee under $30\"}"}`

## Criterion 3: Successful request forwarding

Produced by `serve.py::ask`; test input: POST /ask with run_agent stubbed.

- Trial 1: `HTTP 200 {"query":"vintage tee","selected_item":{"id":"test-item"}}`
- Trial 2: `HTTP 200 {"query":"denim jacket","selected_item":{"id":"test-item"}}`
- Trial 3: `HTTP 200 {"query":"graphic tee","selected_item":{"id":"test-item"}}`

## Criterion 4: Request instrumentation

Produced by `serve.py::log_request`; test input: GET /health JSON log record.

- Trial 1: `{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.027}`
- Trial 2: `{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.024}`
- Trial 3: `{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.026}`

## Criterion 5: Agent failure handling

Produced by `serve.py::ask`; test input: POST /ask with run_agent raising RuntimeError.

- Trial 1: `HTTP 500 {"error":"RuntimeError: simulated model outage"}`
- Trial 2: `HTTP 500 {"error":"RuntimeError: simulated model outage"}`
- Trial 3: `HTTP 500 {"error":"RuntimeError: simulated model outage"}`

## Structured request logs

Actual JSON log lines from these 15 requests:

```json
{"timestamp":"2026-11-30T07:59:40.526+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.244}
{"timestamp":"2026-11-30T07:59:40.527+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.042}
{"timestamp":"2026-11-30T07:59:40.527+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.033}
{"timestamp":"2026-11-30T07:59:40.528+00:00","method":"POST","path":"/ask","input":{"query":null,"wardrobe_items":null},"output":{"status":400,"fields":["error"],"error":"Send JSON with a 'query' field, e.g. {\"query\": \"vintage graphic tee under $30\"}"},"duration_ms":0.059}
{"timestamp":"2026-11-30T07:59:40.528+00:00","method":"POST","path":"/ask","input":{"query":"   ","wardrobe_items":null},"output":{"status":400,"fields":["error"],"error":"Send JSON with a 'query' field, e.g. {\"query\": \"vintage graphic tee under $30\"}"},"duration_ms":0.045}
{"timestamp":"2026-11-30T07:59:40.528+00:00","method":"POST","path":"/ask","input":{"query":"","wardrobe_items":null},"output":{"status":400,"fields":["error"],"error":"Send JSON with a 'query' field, e.g. {\"query\": \"vintage graphic tee under $30\"}"},"duration_ms":0.041}
{"timestamp":"2026-11-30T07:59:40.529+00:00","method":"POST","path":"/ask","input":{"query":" vintage tee ","wardrobe_items":null},"output":{"status":200,"fields":["query","selected_item"]},"duration_ms":0.264}
{"timestamp":"2026-11-30T07:59:40.529+00:00","method":"POST","path":"/ask","input":{"query":"denim jacket","wardrobe_items":null},"output":{"status":200,"fields":["query","selected_item"]},"duration_ms":0.111}
{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"POST","path":"/ask","input":{"query":"graphic tee","wardrobe_items":null},"output":{"status":200,"fields":["query","selected_item"]},"duration_ms":0.099}
{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.027}
{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.024}
{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.026}
{"timestamp":"2026-11-30T07:59:40.530+00:00","method":"POST","path":"/ask","input":{"query":"denim jacket","wardrobe_items":null},"output":{"status":500,"fields":["error"],"error":"RuntimeError: simulated model outage"},"duration_ms":0.1}
{"timestamp":"2026-11-30T07:59:40.531+00:00","method":"POST","path":"/ask","input":{"query":"denim jacket","wardrobe_items":null},"output":{"status":500,"fields":["error"],"error":"RuntimeError: simulated model outage"},"duration_ms":0.128}
{"timestamp":"2026-11-30T07:59:40.532+00:00","method":"POST","path":"/ask","input":{"query":"denim jacket","wardrobe_items":null},"output":{"status":500,"fields":["error"],"error":"RuntimeError: simulated model outage"},"duration_ms":0.098}
```
