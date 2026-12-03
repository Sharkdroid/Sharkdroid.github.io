# Logging & Debugging

The `cascade_cms` library provides normal and debug output modes, driven by the presence and contents of a debug configuration dictionary passed at session start. Both modes record activity to a structured log file, with normal mode focusing on high-level lifecycle events and operation chain results, while debug mode captures full request and response payloads, network headers, and diagnostic details.

---

## Normal Mode Output

In normal mode, the library prints and logs session initialization, per-chain execution lines, and batch summaries. Every successful write operation produces a `[RESULT]: <line>` entry, and script-authored notes appear as `[NOTE]: <text>` lines. The log file is written to the configured log directory (defaulting to the current working environment).

### Normal Logfile Format

```text
[INIT]: cascade_url=... script_name=...
[BATCH-START]
read:e868f539ac1001062cfa029c4c5df4d0
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: success
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` dictionary when opening a `Cascade` session. The log directory and header logging behavior are controlled via keys inside this configuration dictionary.

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger enables verbose request writing, saving individual request and response files and logging detailed request methods and URLs via `[METHOD] URL`.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the logfile and per-request JSON files are written. Can also be set via the `log_dir` parameter on `Cascade`. |
| `show_network_headers` | `bool` | False | When True, logs HTTP request and response headers using `log_network_headers`. |

---

## Debug Logfile Format

The debug logfile records the session lifecycle alongside detailed `[METHOD] URL` lines for every server-touching operation. When verbose mode is active, it writes `{uuid}_request.json` and `{uuid}_response.json` files to the logs folder for requests, omitting responses for trivial success/fail shapes whose keys are a subset of `{"success", "message"}`.

### Sample Debug Log

```text
[METHOD] GET /api/v1/read/page/e868f539ac1001062cfa029c4c5df4d0
read:e868f539ac1001062cfa029c4c5df4d0
```

---

## Interpreting Errors in Debug Mode

When an operation chain fails, the log captures the pipeline state and records the failure via `flush_chain_error()`, which writes the completed pipeline line followed by an alignment block and a `!ERROR:` message. Failures are categorized into four types via `FailureCategory`: `CASCADE` (the API rejected the request via a `CascadeError`), `NETWORK` (a network-layer exception at an operation step), `LIBRARY` (an exception during parsing, request building, or a non-Exception `BaseException`), and `CALLBACK` (an exception raised by user callback code). Per code rules, `[NETWORK]`/`[CASCADE-REST-CMS]` is prepended to the `!ERROR:` message for `NETWORK` and `LIBRARY` failures, while `CASCADE` and `CALLBACK` receive no prefix. Check the failure category and the associated `{uuid}_response.json` file in the debug logs to diagnose API rejections or transport issues.

<!-- synthesized-for: 3.10.2 -->
