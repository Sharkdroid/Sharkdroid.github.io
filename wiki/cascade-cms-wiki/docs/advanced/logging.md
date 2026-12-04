# Logging & Debugging

The library operates in either normal or debug mode, determined by whether a debug configuration dictionary is passed to the `Cascade` constructor. Both modes write comprehensive logs to disk to help you track session lifecycles, operation chains, network requests, and failures.

---

## Normal Mode Output

In normal mode, the session logs lifecycle events, per-chain execution progress, and batch tallies to the configured log directory. The logfile name incorporates the server label and session details to keep runs organized.

### Normal Logfile Format

```text
[INIT] server=prod script=example.py
[CHAIN] e868f539ac1001062cfa029c4c5df4d0 (folder): read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: SUCCESS
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` dictionary containing your settings to the `Cascade` constructor when opening a session.

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger enables verbose logging, which writes per-request JSON payloads and response files to the logs folder and captures additional detail.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | *None* | Directory where the logfile and per-request files are written. Can also be set via the `log_dir` constructor parameter on `Cascade`. |
| `show_network_headers` | `bool` | `False` | When `True`, logs HTTP request and response headers. |

---

## Debug Logfile Format

The debug logfile records the same session structure as normal mode but adds detailed request methods, URLs, payload references, and writes `{uuid}_request.json` and `{uuid}_response.json` files to the logs folder (skipping trivial success/fail response shapes that carry no information beyond the chain line).

### Sample Debug Log

```text
[INIT] server=prod script=example.py
[METHOD] POST https://cascade.example.com/api/v1/read
[CHAIN] e868f539ac1001062cfa029c4c5df4d0 (folder): read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: SUCCESS
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log captures the pipeline execution up to the failing step, followed by the `v` alignment marker and the `!ERROR:` block. The failure category determines the nature of the issue: `CASCADE` indicates the API rejected the request with a `CascadeError`, `NETWORK` points to a network-layer exception, `LIBRARY` covers parsing, request building, or non-Exception base errors from gather, and `CALLBACK` indicates an exception raised by user callback code. Per network and library failure rules, `[NETWORK]` or `[CASCADE-REST-CMS]` is prepended to the error message, while CASCADE and CALLBACK errors have no prefix. Check the failing step index and message in the log alongside the corresponding `{uuid}_request.json` and `{uuid}_response.json` files to diagnose the root cause.

<!-- synthesized-for: 3.10.2 -->
