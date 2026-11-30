# Unit 9 live server smoke record

- Platform: macOS, Python 3.12.13.
- Start command: `PORT=5559 .venv/bin/python -u serve.py`.
- Base URL reached: `http://127.0.0.1:5559`.
- The host process served both requests and emitted the JSON records below.

Health request:

```text
$ curl -fsS http://127.0.0.1:5559/health
{"status":"ok"}
```

The documented `POST /ask` curl command was also sent. It returned HTTP 200
and a session JSON response. The search completed and selected listing
`lst_002`; the session's `error` field reported that the model service rejected
the API key. This verifies HTTP/JSON compatibility, not a successful model
recommendation. Configure a valid `GEMINI_API_KEY` before expecting outfit text.

```text
$ curl -sS -X POST http://127.0.0.1:5559/ask \
    -H 'Content-Type: application/json' \
    -d '{"query": "vintage graphic tee under $30"}' -w '\nHTTP %{http_code}\n'
HTTP 200
```

The actual response contained `query`, `search_results`, and `selected_item`
for `lst_002`, plus `error: "Model service unavailable: The model rejected
your API key..."`; it had no generated outfit or fit card.

Actual structured log lines from the running `serve.py` process:

```json
{"timestamp":"2026-11-30T07:59:09.242+00:00","method":"GET","path":"/health","input":{"query":null,"wardrobe_items":null},"output":{"status":200,"fields":["status"]},"duration_ms":0.353}
{"timestamp":"2026-11-30T07:59:09.871+00:00","method":"POST","path":"/ask","input":{"query":"vintage graphic tee under $30","wardrobe_items":null},"output":{"status":200,"fields":["error","fit_card","outfit_suggestion","parsed","query","search_results","selected_item","wardrobe"],"error":"Model service unavailable: The model rejected your API key. Check GEMINI_API_KEY in your .env file, or create a fresh key at aistudio.google.com."},"duration_ms":613.303}
```
