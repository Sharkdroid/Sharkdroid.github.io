# Logging & Debugging

Cascade CMS REST provides two distinct output modes: a normal mode that records lifecycle markers and chain outcomes, and a debug mode that captures detailed requests, responses, and network payloads. The active mode is determined by the `debug` configuration dictionary passed when instantiating a `Cascade` session. Both modes write output to a structured log file in the configured logging directory.

---

## Normal Mode Output

In normal mode, the library writes lifecycle markers, per-chain execution lines, and batch tallies to both the console and the log file. Each session writes its logfile to `./logs/{SERVER}_{timestamp}_{n}.log`, where `SERVER` is the label from your environment dict. Use the `log_dir` constructor parameter to change the directory.

### Normal Logfile Format

```text
[INIT] cascade_url=... script_name=...
[BATCH-START]
e868f539ac1001062cfa029c4c5df4d0 folder: read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=false
[EXIT-CODE]: 0
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` dictionary to the `Cascade` constructor, as its second argument or as `debug=`. Any dict turns debug mode on, even an empty one (`debug={}`); passing nothing, or `None`, keeps normal mode.

```python
debug_config = {
    "log_dir": "./logs",
    "show_network_headers": False,
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

In debug mode the console stays quiet while the logfile becomes verbose, and each request and response is also written to its own JSON file next to the logfile.

---

## Debug Configuration Options

Debug mode is a single on/off switch (whether `debug` is a dict), and the logger reads only the two keys below. Other keys, such as `log_operations` or `response_line_limit`, are ignored.

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | `"./logs"` | Directory where the logfile and per-request JSON files are stored. The `log_dir` constructor parameter on `Cascade` also sets this and takes precedence. |
| `show_network_headers` | `bool` | `False` | Also log request and response HTTP headers. |

Normal mode uses the `log_dir` constructor parameter only: `Cascade(env, log_dir="./my-logs")`.

---

## Debug Logfile Format

The debug logfile is named `{SERVER}_debug_{timestamp}_{n}.log` and captures detailed method invocations and URLs via `[METHOD] URL` entries, alongside per-request files written directly to the logs folder (such as `{uuid}_request.json` and `{uuid}_response.json` when verbose mode is enabled). Trivial successes or failures are skipped to avoid redundant file clutter.

### Sample Debug Log

```text
[INIT] cascade_url=... script_name=...
[BATCH-START]
[METHOD] GET /api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
e868f539ac1001062cfa029c4c5df4d0 folder: read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=false
[EXIT-CODE]: 0
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the pipeline line followed by an alignment block indicating the failing step index, message, file, and line number. Failures are categorized using the `FailureCategory` enumeration: `CASCADE` (when the API rejects a request with a `CascadeError`), `NETWORK` (for network-layer exceptions), `LIBRARY` (for request building, parsing, or gather exceptions), and `CALLBACK` (for exceptions raised inside user-supplied callback code). For `NETWORK` and `LIBRARY` failures, the `!ERROR:` message is explicitly prefixed with `[NETWORK]` or `[CASCADE-REST-CMS]`, whereas `CASCADE` and `CALLBACK` errors do not carry this prefix. Check the failing step's category and accompanying error variables first when diagnosing issues.

<!-- synthesized-for: 3.10.1 -->
