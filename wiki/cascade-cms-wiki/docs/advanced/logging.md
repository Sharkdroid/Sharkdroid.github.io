# Logging & Debugging

The library operates in either normal or debug mode, determined entirely by the presence and contents of the `debug` dictionary passed to the `Cascade` context manager. Both modes record activity to a shared logfile, with debug mode unlocking granular request/response details and verbose file dumps.

---

## Normal Mode Output

In normal mode, the logger writes concise lifecycle markers, per-chain execution lines, and batch summaries to the console and the logfile. The logfile is saved inside the directory configured for logging (defaulting to the current directory or the path specified in `debug_dir`/`log_dir`) under a name derived from the environment's `SERVER` label.

### Normal Logfile Format

```text
[INIT] cascade_url: ... script: ...
[BATCH-START]
[RESULT]: read e868... (folder)
[CHAIN-ERROR] read e868... (folder) -> edit
v
!ERROR: [CASCADE-REST-CMS] asset not found
[BATCH-END] succeeded: 1, failed: 1, total: 2
[EXIT-CODE]: failure
```

---

## Enabling Debug Mode

To turn debug mode on, pass a configuration dictionary containing your settings into the `debug` parameter of the `Cascade` constructor alongside your environment variables:

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger enables verbose request and response tracking, writes individual JSON payload files for requests and responses, and records network headers if requested.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | `None` | Sets the directory where the logfile and per-request JSON files are written. Can also be set via the `log_dir` constructor parameter on `Cascade`. |
| `show_network_headers` | `bool` | `False` | When `True`, also logs HTTP request and response headers in verbose mode. |

---

## Debug Logfile Format

The debug logfile follows the same naming and location pattern as normal mode, but includes detailed `[METHOD] URL` lines for every server-touching operation via `log_request_detail`. Additionally, verbose mode writes `{uuid}_request.json` and `{uuid}_response.json` files to the logs folder for non-trivial operations.

### Sample Debug Log

```text
[INIT] cascade_url: ... script: ...
[BATCH-START]
[METHOD] GET https://cascade.server.edu/api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[RESULT]: read e868... (folder)
[BATCH-END] succeeded: 1, failed: 0, total: 1
[EXIT-CODE]: success
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the logger records a stopped chain line using `flush_chain_error()`, displaying the pipeline text via `render_complete()` followed by a `v` alignment marker and an `!ERROR:` block indicating the failing step index, file, line, and message. Failures are categorized into four types via `FailureCategory`: `CASCADE` (where the API rejected the request with a `CascadeError`), `NETWORK` (network-layer exceptions at an operation step), `LIBRARY` (parsing, request building, or base exceptions), or `CALLBACK` (exceptions raised inside user callback code). Per code facts, `[NETWORK]` or `[CASCADE-REST-CMS]` prefixes are prepended to network and library error messages, while `CASCADE` and `CALLBACK` errors receive no prefix. Look first at the `!ERROR:` block and its category to determine whether the failure originated from the remote CMS API, a network drop, local code parsing, or a custom callback function.

<!-- synthesized-for: 3.10.2 -->
