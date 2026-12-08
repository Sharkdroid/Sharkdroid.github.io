# Logging & Debugging

The library operates in either normal or debug mode, determined entirely by whether a debug configuration dictionary is passed when opening a session. Both modes record run details to a logfile, while debug mode additionally captures granular request and response information.

---

## Normal Mode Output

In normal mode, execution records lifecycle events, a per-chain summary line as each operation completes, and a final batch tally. The logfile location and name pattern are determined by the log directory settings and session configuration.

### Normal Logfile Format

```text
[INIT] cascade_url: https://... script_name: script.py
[CHAIN-START] e868f539ac1001062cfa029c4c5df4d0
[RESULT]: read e868f539ac1001062cfa029c4c5df4d0
[BATCH-END] succeeded: 1 total: 1 has_reportable_failure: False
[EXIT-CODE]: success
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` configuration dictionary to the `Cascade` constructor alongside your environment variables.

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is enabled, additional request details, headers (if enabled), and individual payload files are recorded for operation steps.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the logfile and per-request JSON files are stored. |
| `show_network_headers` | `bool` | False | Whether to log HTTP request and response headers. |

---

## Debug Logfile Format

The debug logfile follows the standard name pattern inside the configured log directory and records per-request details including method, URL, and payload references. In verbose mode, it writes `{uuid}_request.json` and `{uuid}_response.json` files to the logs folder for each non-trivial operation.

### Sample Debug Log

```text
[CHAIN-START] e868f539ac1001062cfa029c4c5df4d0
[METHOD] GET https://.../api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[RESULT]: read e868f539ac1001062cfa029c4c5df4d0
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the failure is categorized into one of four categories defined by `FailureCategory`: `CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK`. `CASCADE` errors occur when the API rejects the request. `NETWORK` failures represent network-layer exceptions, `LIBRARY` covers parsing or request-building errors, and `CALLBACK` captures exceptions raised by user callback code. Inspect the rendered chain line, the error message block, and any associated request/response JSON files in the log directory to determine which step failed and why.

<!-- synthesized-for: 3.10.2 -->
