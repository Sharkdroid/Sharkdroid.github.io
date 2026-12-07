# Logging & Debugging

The library operates in two output modes, normal and debug, determined by whether a debug configuration dictionary is supplied to the `Cascade` session. Both modes write comprehensive session output to a log file, while normal mode keeps console and logfile output streamlined and debug mode unlocks deeper network and payload tracking.

---

## Normal Mode Output

Normal mode logs initialization, lifecycle events, per-chain execution lines, and batch summaries. Every run writes its output to a log file in the configured log directory.

### Normal Logfile Format

```text
[INIT] cascade_url=... script=...
[BATCH-START]
[CASCADE-REST-CMS] e868.../folder: read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=false
[EXIT-CODE]: SUCCESS
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` dictionary containing your settings into the `Cascade` constructor along with your environment variables.

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the session log file and per-request files are written. |
| `show_network_headers` | `bool` | False | When enabled along with debug mode, logs HTTP request and response headers. |

---

## Debug Logfile Format

The debug log file captures the same lifecycle structure as normal mode while adding verbose HTTP method tracking, request/response bodies, and network header details when enabled. In verbose mode, individual request and response payloads are written alongside the log file as `{uuid}_request.json` and `{uuid}_response.json` (skipping trivial success/fail shapes where no extra detail is present).

### Sample Debug Log

```text
[INIT] cascade_url=... script=...
[BATCH-START]
[METHOD] GET https://.../api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[CASCADE-REST-CMS] e868.../folder: read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=false
[EXIT-CODE]: SUCCESS
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the exact pipeline line where execution stopped, followed by a `v` marker and an `!ERROR:` block detailing the failure. Failures are categorized using the `FailureCategory` enum: `CASCADE` (the API rejected the request via a `CascadeError`), `NETWORK` (a network-layer exception at an operation step), `LIBRARY` (an exception during parsing, request building, or non-Exception base exceptions from gather), or `CALLBACK` (an exception raised by user callback code). For `NETWORK` and `LIBRARY` categories, `[NETWORK]` or `[CASCADE-REST-CMS]` is prepended to the `!ERROR:` message, while `CASCADE` and `CALLBACK` errors receive no prefix. Look first at the failing step index and its category to determine whether the issue originated from the remote CMS server, local network connectivity, client-side data parsing, or custom callback logic.

<!-- synthesized-for: 3.10.2 -->
