# Logging & Debugging

The library operates in two distinct logging modes: normal mode and debug mode, determined by the presence and contents of the `debug` configuration dictionary passed to the `Cascade` session. Both modes record a complete transcript of the session to a logfile, keeping track of operation chains, batch progress, and final outcomes.

---

## Normal Mode Output

In normal mode, the library records session initialization, lifecycle markers, per-chain execution lines, and batch summaries. Every run writes its output to a dedicated logfile inside the designated log directory.

### Normal Logfile Format

```text
[INIT]: prod at https://cascade.example.com
[BATCH-START]
e868f539ac1001062cfa029c4c5df4d0 (folder) -> read -> [SUCCESS]
1234567890abcdef1234567890abcdef (page) -> read -> edit: Page -> [FAILURE]
v
!ERROR: [CASCADE-REST-CMS] Asset not found
[BATCH-END] succeeded: 1, total: 2, has_reportable_failure: True
[EXIT-CODE]: FAILURE
```

---

## Enabling Debug Mode

To turn debug mode on, configure a debug dictionary and pass it to the `Cascade` constructor alongside your environment variables. 

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger enables verbose logging, which writes per-request JSON payloads and response files to disk for each operation step.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the session logfile and request/response JSON files are saved. Can also be passed as `log_dir` directly to the `Cascade` constructor. |
| `show_network_headers` | `bool` | False | When True, logs HTTP request and response headers for network calls. |

---

## Debug Logfile Format

The debug logfile follows the same structural pattern as normal mode but includes granular request details, method URLs, and network headers if enabled. Additionally, the logger writes individual `{uuid}_request.json` and `{uuid}_response.json` files to the logs folder for non-trivial operations.

### Sample Debug Log

```text
[INIT]: prod at https://cascade.example.com
[BATCH-START]
[METHOD] GET https://cascade.example.com/api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
e868f539ac1001062cfa029c4c5df4d0 (folder) -> read -> [SUCCESS]
[BATCH-END] succeeded: 1, total: 1, has_reportable_failure: False
[EXIT-CODE]: SUCCESS
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the pipeline up to the failure point using a `v` marker followed by an `!ERROR:` block. Failures are categorized into four distinct categories via `FailureCategory`: `CASCADE` (where the API rejected the request via a `CascadeError`), `NETWORK` (a network-layer exception at an operation step), `LIBRARY` (an exception during parsing, request building, or a non-Exception `BaseException`), and `CALLBACK` (an exception raised within user callback code). For `NETWORK` and `LIBRARY` failures, `[NETWORK]` or `[CASCADE-REST-CMS]` is prepended to the message. Inspect the failing step index and error message in the log to determine whether the issue originated from the CMS API, the network layer, or custom callback logic.

<!-- synthesized-for: 3.10.2 -->
