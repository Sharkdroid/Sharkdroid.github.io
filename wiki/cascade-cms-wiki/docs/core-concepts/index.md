# Core Concepts

Every Cascade CMS script is built from a cohesive set of components: a session object that manages your connection, an operations builder, operation chains that queue work until you explicitly submit it, and structured results returned as values.

---

## The session entry point

The `Cascade` class (also importable as `CascadeWrapperBase`) acts as the primary context-manager entry point tying together the logger, REST driver, and Operations builder for a single script/session. Failure handling is owned by this context manager, not the caller: a `CascadeError`, a network error, or a library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code—code written after the `with` block does not run in that case. Pass `exit_on_failure=False` (e.g., when embedding this in a longer-lived process, such as an MCP server) to have `__exit__` never raise, leaving results available to the caller as values via `.success`/`.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "myserver.com",
    "API_KEY": "abc123xyz",
    "CASCADE_URL": "https://myserver.com/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
Cascade(environment_variables: EnvironmentVars, *, exit_on_failure: bool = True, debug: bool = False, log_file: str | None = None)
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The hostname or IP address of the Cascade CMS server. |
| `API_KEY` | The authentication API key for executing requests. |
| `CASCADE_URL` | The base URL endpoint for the Cascade CMS REST API. |

- `environment_variables`: A dictionary satisfying the `EnvironmentVars` TypedDict containing your server connection details.
- `exit_on_failure`: A boolean flag determining whether the context manager exits the script with a non-zero code if any chain fails. Defaults to `True`.
- `debug`: A boolean flag to enable verbose logging output. Defaults to `False`.
- `log_file`: An optional string specifying a custom file path for writing execution logs.

---

## Operations

The `Operations` builder provides a fluent interface for Cascade CMS REST API operations. Every method called on it starts a **new** `OperationChain` and returns it, so further `.then()` or operation calls extend that chain rather than a shared queue. Chains are collected until `submit_requests()` runs them all concurrently and clears them.

| Method | Description |
| :--- | :--- |
| `create` | Creates a new asset using a payload. |
| `read` | Reads an asset by its identifier or path. |
| `edit` | Saves modifications to one or more modified assets. |
| `delete` | Deletes an asset. |
| `copy` | Copies an asset to a destination container. |
| `move` | Moves an asset to a new location. |
| `publish` | Publishes or unpublishes an asset. |
| `search` | Searches for assets matching specific criteria. |
| `checkIn` | Checks in an asset with an optional comment. |
| `checkOut` | Checks out an asset, returning a working copy identifier. |
| `listSites` | Lists available sites on the server. |
| `readAudits` | Reads audit logs based on parameters. |
| `listSubscribers` | Lists subscribers for an asset. |
| `siteCopy` | Copies an entire site. |
| `readAccessRights` | Reads access control settings for an asset. |
| `editAccessRights` | Modifies access control settings for an asset. |
| `readWorkflowSettings` | Reads workflow configuration settings. |
| `editWorkflowSettings` | Modifies workflow configuration settings. |
| `listMessages` | Lists inbox messages. |
| `markMessage` | Marks a message with a specific status. |
| `deleteMessage` | Deletes a message from the inbox. |
| `readPreferences` | Reads user preferences. |
| `editPreference` | Modifies a user preference. |
| `readWorkflowInformation` | Reads workflow information for an active workflow. |
| `performWorkflowTransition` | Performs a transition action on an active workflow. |

For full parameter signatures and return types, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps consisting of requests and callbacks. Each step receives the previous step's result as its input. Chains do not execute anything until `submit_requests()` is called on the session. Additionally, a callback returning `None` is treated as a side effect, causing the previous result to carry through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(asset):
    print(f"Inspecting asset: {asset}")

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts an asset, a list of assets, or a callable producing them from the previous node's result. The callable form is typically used in a `read → then(transform) → edit` pipeline to modify and save an asset back to the server. The edited asset's own identifier fields determine how its per-request endpoint is addressed.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers, it fans out into one independent chain per identifier rather than combining them into a single batch request. Any further steps chained onto it are applied to every individual chain. Chains run concurrently, but the individual steps inside each chain remain sequential, ensuring that a failure in one chain does not impact or halt the execution of others.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

with Cascade(environment_variables) as cascade:
    id1 = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    id2 = IdentifierType(identifier="87654321-4321-6543-2143-876543210987", asset_type="page")
    
    cascade.operations.read([id1, id2]).publish()
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` collection containing one result per chain in the exact order the chains were created. It exposes `.success` (containing values from chains that did not fail) and `.failed` (containing a `ChainFailure` record for each failed chain). The library handles failures internally by recording error objects rather than abruptly raising exceptions mid-batch, meaning callers can inspect values directly without needing `try/except` blocks.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests()

    for item in results.success:
        print("Success:", item)
        
    for failure in results.failed:
        print(f"Failed at step {failure.step}: {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a built-in script logger utility (`script_log`) that allows you to write custom notes directly into the execution run's log file. It can be called from anywhere within your script; if invoked outside an active session, it safely no-ops, and sensitive credentials are automatically redacted.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom asset migration script phase.")
```

---

## Identifiers

Assets in Cascade can be referenced in two ways: by their unique UUID along with their asset type (`IdentifierType`), or by their site name and path (`PathBase` / `Path`). The library provides helper functions to convert raw dictionaries returned by API responses into structured identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
identifier = to_identifier(raw_data)
```

---

## Next Steps

Check out [Examples](../examples/main-patterns.md) for task-oriented recipes and [Advanced](../advanced/index.md) for logging and CPU-heavy callbacks.

<!-- synthesized-for: 3.10.2 -->
