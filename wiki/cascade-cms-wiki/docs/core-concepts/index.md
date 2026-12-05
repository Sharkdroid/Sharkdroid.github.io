# Core Concepts

Every script in `cascade-cms-rest` is built around a unified flow: you open a single session object, use its operations builder to define independent operation chains, submit them as a batch, and handle the returned results as values. This page explains the core mental model and the pieces every script relies on.

---

## The session entry point

The primary entry point for any script is the `Cascade` class, used as a context manager. (`CascadeWrapperBase` is an alias for the same class, but `Cascade` is the preferred name). Opening a `Cascade` session sets up the logger, the REST driver, and the operations builder. When the `with` block exits, the session automatically triggers the batch execution and finalizes logging. By default, `exit_on_failure=True`, meaning any recorded failure will end the script with a non-zero exit code, and code written after the `with` block will not run. You can pass `exit_on_failure=False` (for example, when embedding the library inside a long-lived process like an MCP server) to prevent `__exit__` from ever raising, leaving results available via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "cascade.example.com",
    "API_KEY": "abc123xyz",
    "CASCADE_URL": "http://cascade.example.com:8080/api/v1",
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
__init__(environment_variables: EnvironmentVars, exit_on_failure: bool = True, log_dir: str | Path | None = None, debug: bool = False) -> None
```

| Environment Key | Description |
| :--- | :--- |
| `SERVER` | The hostname or IP address of the Cascade CMS server. |
| `API_KEY` | The API authentication key used for REST requests. |
| `CASCADE_URL` | The base URL for the Cascade CMS REST API endpoints. |

- `environment_variables`: A dictionary containing the required connection keys (`SERVER`, `API_KEY`, `CASCADE_URL`).
- `exit_on_failure`: Controls whether the context manager exits the script with a non-zero exit code if any chain fails (defaults to `True`).
- `log_dir`: Optional directory path to store operation logs.
- `debug`: Enables verbose logging output when set to `True`.

---

## Operations

The operations builder is available on the session via `cascade.operations`. Every method called on it starts a **new** `OperationChain` and returns it immediately rather than executing right away or returning a result. Further calls like `.then()` or additional operations extend that specific chain.

| Operation Method | Description |
| :--- | :--- |
| `read` | Retrieve an asset or a list of assets from Cascade CMS. |
| `edit` | Save one or more modified assets via a POST request. |
| `delete` | Delete an asset with optional workflow and unpublish settings. |
| `copy` | Copy an asset to a destination container with a new name. |
| `move` | Move an asset to a destination container with optional renaming. |
| `publish` | Publish an asset with unpublish control parameters. |
| `search` | Search for assets in a site using terms and fields. |
| `checkIn` | Check in a working copy asset with an accompanying comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List all available sites in Cascade CMS. |
| `readAudits` | Read system or asset audit logs based on parameters. |
| `listSubscribers` | List subscribers for a given asset identifier. |
| `siteCopy` | Copy an entire site from an original to a new name. |
| `readAccessRights` | Read access control entries for an asset. |
| `editAccessRights` | Modify access control list entries on an asset. |
| `readWorkflowSettings` | Read workflow definitions and inheritance settings. |
| `editWorkflowSettings` | Update workflow settings and inheritance rules. |
| `listMessages` | List inbox messages for the user. |
| `markMessage` | Mark an inbox message with a specific type. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Update a single user preference name and value. |
| `readWorkflowInformation` | Read active workflow instance information and steps. |
| `performWorkflowTransition` | Perform a transition on an active workflow. |

For full signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps consisting of REST operations and local callbacks. Each step receives the result of the previous step as its input. Nothing actually runs until the batch is submitted via `submit_requests()`. A callback function returning `None` is treated as a side effect, passing the previous result through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Processed result:", result)
    return None

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` step accepts an asset, a list of assets, or a callable producing an asset or list of assets. The callable form is the most common pattern when modifying retrieved assets, taking the previous node's result and returning the updated asset. The edited asset's identity is determined automatically from its own internal fields.

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(rewrite).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers rather than a single value, the library automatically fans out into one independent chain per identifier. Any chained operations (like `.then()` or `.edit()`) are applied to every individual chain. Chains run concurrently, while the individual steps within each chain remain strictly sequential. A failure in one chain does not stop or affect any other chain.

```python
with Cascade(environment_variables) as cascade:
    page_a = IdentifierType(identifier="11111111-1111-1111-1111-111111111111", asset_type="page")
    page_b = IdentifierType(identifier="22222222-2222-2222-2222-222222222222", asset_type="page")
    
    cascade.operations.read([page_a, page_b]).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` container containing one result per chain in creation order. It provides `.success` (results from chains that did not fail) and `.failed` (a list of `ChainFailure` error records naming the exact step and category). Callers do not need `try/except` blocks for routine API errors; errors like `CascadeError` are returned as values directly from the chain execution.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure in results.failed:
        print(f"Chain {failure.chain_index} failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The `script_log` helper lets you write custom notes directly into the run's log file. It can be called from anywhere within an active session, automatically redacting secrets, and behaves safely if called outside of a session context.

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch migration of legacy pages.")
    cascade.operations.read(page_id)
    results = cascade.submit_requests()
```

---

## Identifiers

Assets can be addressed in two primary ways: by an identifier object combining a UUID and an asset type, or using path-based references. Helper utilities like `to_identifier` and `to_identifiers` transform raw dictionaries from API responses into proper `IdentifierType` objects.

```python
from cascade_cms.cmstypes import IdentifierType
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
identifier = to_identifier(raw_data)
```

---

## Next Steps

Explore [Examples](../examples/main-patterns.md) for practical, task-oriented recipes or check out [Advanced](../advanced/index.md) for deeper dives into logging and CPU-heavy callbacks.

<!-- synthesized-for: 3.10.2 -->
