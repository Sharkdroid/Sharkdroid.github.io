# Logging & Debugging

The library operates in either normal or debug mode, which is controlled by the `debug` configuration dictionary passed to the `Cascade` context manager. Both modes record a complete record of execution in a logfile in the designated log directory.

---

## Normal Mode Output

In normal mode, execution logs lifecycle markers, a line for each operation chain, and batch completion tallies to the configured logfile. Logfiles are written within the directory specified by the configuration or constructor parameters.

### Normal Logfile Format

```text
[INIT] ...
[BATCH-START]
[RESULT]: ...
[EXIT-CODE]: ...
```

---

## Enabling Debug Mode

To turn debug mode on, configure the `debug` dictionary with options such as `log_dir` and pass it to the `Cascade` constructor alongside the environment variables.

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
| `log_dir` | `str | os.PathLike` | None | Directory where logfiles and request/response JSON files are written. Can also be set via the `log_dir` constructor parameter. |
| `show_network_headers` | `bool` | `False` | When True, logs HTTP request and response headers. |

---

## Debug Logfile Format

The debug logfile records additional detailed information about network calls. In verbose mode, individual request and response payloads are written as `{uuid}_request.json` and `{uuid}_response.json` files next to the logfile.

### Sample Debug Log

```text
[METHOD] URL
[RESULT]: ...
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log captures the exact failing step and categorizes the issue using the `FailureCategory` values: `CASCADE` (when the API rejects the request with a `CascadeError`), `NETWORK` (for network-layer errors), `LIBRARY` (for request building, parsing, or gather exceptions), or `CALLBACK` (for errors raised inside user callback functions). Examine the failure category and the associated error message and stack trace to diagnose the issue.

<!-- synthesized-for: 3.10.2 -->
