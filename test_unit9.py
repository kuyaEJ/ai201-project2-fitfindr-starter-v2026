#!/usr/bin/env python3
"""Repeatable, model-free checks and evidence for the Unit 9 HTTP adapter."""

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import serve


TRIALS = 3
results = []
log_entries = []


def record_request(level, format_string, line):
    entry = json.loads(line)
    log_entries.append(entry)
    return entry


def run_group(number, name, target, request_and_check, output_description):
    outcomes = []
    outputs = []
    for _ in range(TRIALS):
        with patch.object(serve.app.logger, "log", side_effect=record_request):
            passed, output = request_and_check()
        outcomes.append(passed)
        outputs.append(output)
    verdict = "MET" if all(outcomes) else "MISSED"
    results.append((number, name, target, outcomes, verdict, output_description, outputs))


def health_trial():
    response = serve.app.test_client().get("/health")
    body = response.get_json()
    return response.status_code == 200 and body == {"status": "ok"}, (
        f"HTTP {response.status_code} {json.dumps(body, separators=(',', ':'))}"
    )


def invalid_trial(body):
    response = serve.app.test_client().post("/ask", json=body)
    payload = response.get_json()
    return response.status_code == 400 and isinstance(payload.get("error"), str), (
        f"HTTP {response.status_code} {json.dumps(payload, separators=(',', ':'))}"
    )


def forwarding_trial(query):
    session = {"query": query.strip(), "selected_item": {"id": "test-item"}}
    with patch("serve.run_agent", return_value=session) as agent:
        response = serve.app.test_client().post("/ask", json={"query": query})
    payload = response.get_json()
    passed = (
        response.status_code == 200
        and payload == session
        and agent.call_args.args[0] == query.strip()
    )
    return passed, f"HTTP {response.status_code} {json.dumps(payload, separators=(',', ':'))}"


def failure_trial():
    with patch("serve.run_agent", side_effect=RuntimeError("simulated model outage")):
        response = serve.app.test_client().post("/ask", json={"query": "denim jacket"})
    payload = response.get_json()
    entry = log_entries[-1]
    passed = (
        response.status_code == 500
        and "simulated model outage" in payload.get("error", "")
        and entry["output"]["status"] == 500
        and "simulated model outage" in entry["output"].get("error", "")
    )
    return passed, f"HTTP {response.status_code} {json.dumps(payload, separators=(',', ':'))}"


def instrumentation_trial():
    response = serve.app.test_client().get("/health")
    entry = log_entries[-1]
    timestamp = datetime.fromisoformat(entry["timestamp"])
    passed = (
        response.status_code == 200
        and timestamp.utcoffset() is not None
        and entry["method"] == "GET"
        and entry["path"] == "/health"
        and "input" in entry
        and entry["output"]["status"] == 200
        and entry["duration_ms"] >= 0
    )
    return passed, json.dumps(entry, separators=(",", ":"))


def main():
    serve.app.testing = True
    run_group(1, "Health endpoint", "3/3", health_trial, "GET /health")

    invalid_bodies = ({}, {"query": "   "}, {"query": ""})
    invalid_index = iter(invalid_bodies)
    run_group(
        2, "Invalid query rejection", "3/3",
        lambda: invalid_trial(next(invalid_index)),
        "POST /ask with missing or blank query",
    )

    queries = iter((" vintage tee ", "denim jacket", "graphic tee"))
    run_group(
        3, "Successful request forwarding", "3/3",
        lambda: forwarding_trial(next(queries)),
        "POST /ask with run_agent stubbed",
    )

    run_group(
        4, "Request instrumentation", "3/3",
        instrumentation_trial,
        "GET /health JSON log record",
    )
    run_group(
        5, "Agent failure handling", "3/3",
        failure_trial,
        "POST /ask with run_agent raising RuntimeError",
    )

    for number, name, target, outcomes, verdict, _, _ in results:
        cells = " | ".join("PASS" if outcome else "FAIL" for outcome in outcomes)
        print(f"| {number}. {name} | {target} | {cells} | {verdict} |")

    evidence = [
        "# Unit 9 run record",
        "",
        "- Command: `.venv/bin/python test_unit9.py`",
        "- Runtime: Python 3.12; Flask test client; no model/API calls.",
        "- Each criterion: three trials. `run_agent` is stubbed for success/failure cases.",
        "- Logs: JSON request records emitted by `serve.py::log_request`.",
        "",
        "| Criterion | Target | Try 1 | Try 2 | Try 3 | Verdict |",
        "|---|---|---|---|---|---|",
    ]
    for number, name, target, outcomes, verdict, _, _ in results:
        cells = " | ".join("PASS" if outcome else "FAIL" for outcome in outcomes)
        evidence.append(f"| {number}. {name} | {target} | {cells} | {verdict} |")

    for number, name, _, _, _, description, outputs in results:
        evidence += [
            "",
            f"## Criterion {number}: {name}",
            "",
            f"Produced by `serve.py::{'health' if number == 1 else 'ask' if number in (2, 3, 5) else 'log_request'}`; test input: {description}.",
            "",
        ]
        evidence.extend(f"- Trial {index}: `{output}`" for index, output in enumerate(outputs, 1))

    evidence += ["", "## Structured request logs", "", "Actual JSON log lines from these 15 requests:", "", "```json"]
    evidence.extend(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) for entry in log_entries)
    evidence += ["```", ""]
    output_path = Path("results/unit9-run.md")
    output_path.parent.mkdir(exist_ok=True)
    output_path.write_text("\n".join(evidence), encoding="utf-8")
    print(f"\nWrote {output_path} with {len(log_entries)} request records.")
    if not all(all(result[3]) for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
