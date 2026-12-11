# Logging & Debugging

The library operates in either normal or debug mode, determined entirely by the presence and contents of the `debug` dictionary passed to `Cascade`. Both modes write execution records to a log file, but debug mode unlocks verbose request-response details and payload dumps.

---

## Normal Mode Output

In normal mode, the session logs lifecycle markers, a line for each executed operation chain, a final batch tally, and the exit code. The logfile is saved inside the directory specified by `log_dir`.

### Normal Logfile Format

```text
[INIT] cascade_url=... script_name=...
[BATCH-START]
[CHAIN] e868f539ac1001062cfa029c4c5df4d0 folder: read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: 0
```

---

## Enabling Debug Mode

To turn debug mode on, configure the `debug` dictionary with keys such as `log_dir` and pass it to the `Cascade` constructor alongside your environment variables.

```python
debug_config = {
    "log_dir": "./logs",
    "show_network_headers": False,
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger captures deeper request details and writes verbose file artifacts for requests and responses.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the logfile and per-request JSON files are written. Can also be set via the `log_dir` constructor parameter on `Cascade`. |
| `show_network_headers` | `bool` | `False` | Controls whether HTTP request and response headers are logged in verbose mode. |

---

## Debug Logfile Format

The debug logfile captures the session timeline alongside per-request method calls and URL details. In verbose mode, the logger writes individual `{uuid}_request.json` and `{uuid}_response.json` files to the logs folder (skipping responses with a trivial success/fail shape).

### Sample Debug Log

```text
[INIT] cascade_url=... script_name=...
[BATCH-START]
[METHOD] GET /api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[CHAIN] e868f539ac1001062cfa029c4c5df4d0 folder: read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: 0
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the logger records the exact step where execution stopped and categorizes the failure according to the `FailureCategory` enum: `CASCADE` (rejected by the API), `NETWORK` (network-layer exceptions), `LIBRARY` (internal parsing, request building, or non-Exception base errors), or `CALLBACK` (exceptions raised by user callback code). Look first at the failed chain's step index and its `!ERROR:` block in the log file to identify whether the issue originated from the CMS API, the network layer, user code, or library logic.

<!-- synthesized-for: 3.10.2 -->
