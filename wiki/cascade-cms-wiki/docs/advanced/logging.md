# Logging & Debugging

The library operates in two output modes, normal and debug, determined by whether a debug configuration dictionary is supplied to the `Cascade` constructor. Both modes record activity to a logfile, with normal mode capturing concise lifecycle and chain outcome data, and debug mode enabling additional request and response details.

---

## Normal Mode Output

Normal mode prints and logs session lifecycle markers, per-chain execution lines, and batch tallies. The logfile records the run's final exit code and uses the server label defined in the environment variables for its name pattern.

### Normal Logfile Format

```text
[INIT] cascade-cms-rest starting for server prod at ...
[BATCH-START]
[RESULT]: e868f539ac1001062cfa029c4c5df4d0 (folder): read
[BATCH-END] succeeded: 1, total: 1
[EXIT-CODE]: success
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` configuration dictionary to the `Cascade` constructor alongside your environment variables, specifying the log directory and optional settings.

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger additionally records request details, network headers (if enabled), and writes per-request JSON files to the log directory.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | `None` | The directory where the logfile and per-request JSON files are written. |
| `show_network_headers` | `bool` | `False` | Whether to log HTTP request and response headers. |

---

## Debug Logfile Format

The debug logfile follows the standard name pattern and records request details (`[METHOD] URL`) once per server-touching operation, alongside per-request `{uuid}_request.json` and `{uuid}_response.json` files written to the logs folder in verbose mode.

### Sample Debug Log

```text
[METHOD] GET /api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[RESULT]: e868f539ac1001062cfa029c4c5df4d0 (folder): read
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the stopped chain's line along with a `v` marker and `!ERROR:` block indicating the failing step index and message. Failures are categorized into four types: `CASCADE` (the API rejected the request via a `CascadeError`), `NETWORK` (a network-layer exception at an operation step), `LIBRARY` (an exception during parsing, request building, or a non-Exception `BaseException` from gather), and `CALLBACK` (an exception raised by user callback code). For `NETWORK` and `LIBRARY` failures, `[NETWORK]`/`[CASCADE-REST-CMS]` is prepended to the `!ERROR:` message.

<!-- synthesized-for: 3.10.2 -->
