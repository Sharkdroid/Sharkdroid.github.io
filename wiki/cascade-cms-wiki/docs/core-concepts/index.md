# Core Concepts

Every script in `cascade-cms-rest` is built around a single session object that coordinates requests, an operations builder, and operation chains that execute only when explicitly submitted. This page explains how these pieces fit together from session creation down to results handling.

---

## The session entry point

The `Cascade` class (also importable under its alias `CascadeWrapperBase`) serves as the context-manager entry point tying together the logger, REST driver, and Operations builder for a single script or session. Failure handling is owned by this context manager rather than the caller: a `CascadeError`, a network error, or a library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`. A broken batch raises `CascadeBatchError`. At `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code—code written after the `with` block does not run in that case. Pass `exit_on_failure=False` (such as when embedding this in a longer-lived process like an MCP server) to have `__exit__` never raise, keeping results available to the caller as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "cms.example.com",
    "API_KEY": "secret-key",
    "CASCADE_URL": "http://cms.example.com:8080/api/v1"
}

with Cascade(environment_variables, exit_on_failure=True) as cascade:
    pass
```

### Constructor

```python
Cascade(environment_variables: EnvironmentVars, exit_on_failure: bool = True)
```

| Key | Description |
| --- | --- |
| `SERVER` | The Cascade CMS server hostname or IP. |
| `API_KEY` | The API authentication key for making requests. |
| `CASCADE_URL` | The full base URL for the Cascade CMS REST endpoint. |

* `environment_variables`: A dictionary satisfying the `EnvironmentVars` typed dictionary containing connection parameters (`SERVER`, `API_KEY`, `CASCADE_URL`).
* `exit_on_failure`: A boolean flag determining whether `__exit__` exits the script with a non-zero status code if any chain fails. Defaults to `True`.

---

## Operations

The operations builder (`Operations`) provides a fluent interface for Cascade CMS REST API operations. Every method called on it starts a **new** `OperationChain` and returns it, so further `.then()` or operation calls extend that chain rather than a shared queue. Chains are collected until `submit_requests()` runs them all concurrently and clears them.

| Method | Description |
| --- | --- |
| `read` | Reads an asset by identifier. |
| `edit` | Saves one or more modified assets via a POST request. |
| `delete` | Deletes an asset, with options for workflows and unpublishing. |
| `create` | Creates a new asset from a payload. |
| `copy` | Copies an asset to a destination container with a new name. |
| `move` | Moves an asset or multiple destinations to a container. |
| `publish` | Publishes an asset. |
| `search` | Searches for assets matching specific terms and fields. |
| `checkIn` | Checks in an asset with a check-in comment. |
| `checkOut` | Checks out an asset, returning a working copy. |
| `listSites` | Lists available sites. |
| `readAudits` | Reads audit records based on parameters. |
| `listSubscribers` | Lists subscribers for an asset. |
| `siteCopy` | Copies an entire site. |
| `readAccessRights` | Reads access control entries for an asset. |
| `editAccessRights` | Modifies access control lists and entries. |
| `readWorkflowSettings` | Reads workflow configuration settings. |
| `editWorkflowSettings` | Updates workflow configuration settings. |
| `listMessages` | Lists inbox messages. |
| `markMessage` | Marks an inbox message with a mark type. |
| `deleteMessage` | Deletes an inbox message. |
| `readPreferences` | Reads user preferences. |
| `editPreference` | Edits a user preference name and value. |
| `readWorkflowInformation` | Reads workflow details and steps for an asset. |
| `performWorkflowTransition` | Performs a workflow step transition. |

For full signatures and detailed parameters, refer to [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps consisting of operations and callbacks. Each step receives the previous step's result, and nothing runs until the batch is submitted. A callback returning `None` is treated as a side effect, passing the previous result through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Processed result:", result)
    return None

with Cascade(environment_variables) as cascade:
    target = IdentifierType(identifier="12345678-1234-1234-1234-1234567890ab", asset_type="page")
    cascade.operations.read(target).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` step accepts an asset, a list of assets, or a callable producing an asset or list of assets from the previous node's result. The callable form is typically used in a `read → then(transform) → edit` pipeline to transform retrieved asset data before writing it back. The edited asset's identity is determined automatically by its own ID, path, and site fields.

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers rather than a single one, it fans out into one independent chain per identifier (Approach A). Any further steps like `.then()` or `.edit()` are applied to every individual chain in the resulting `ChainGroup`. Chains run concurrently while steps inside each chain stay strictly sequential, meaning one chain's failure does not stop or affect any other.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_a, page_b]).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` collection containing one result per chain in chain-creation order. It provides `.success` (results from chains that completed without failure) and `.failed` (a list of `ChainFailure` records naming the exact step, node type, and category where errors occurred). Callers do not need `try/except` blocks for API-level logic errors or `isinstance` checks against error types during normal iteration over `.success` and `.failed`, as failures are captured cleanly into failure objects.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure_item in results.failed:
        print(f"Failed at step {failure_item.step}: {failure_item.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a module-level `script_log` utility to write custom notes directly into the run's logfile. It can be called from anywhere inside or outside an active session (though notes written outside an active session are buffered or handled according to runner context), and all logged content automatically redacts sensitive data like API keys.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting batch asset migration process.")
```

---

## Identifiers

Assets can be addressed in two primary ways: by a unique identifier UUID combined with its asset type (`IdentifierType`), or via site and path information (`PathBase` / `Path`). The utilities `to_identifier` and `to_identifiers` transform raw dictionary representations returned by API responses into structured identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-1234-1234-1234567890ab", "type": "page"}
ident = to_identifier(raw_data)
```

---

## Next Steps

Review [Examples](../examples/main-patterns.md) for practical task-oriented recipes or visit [Advanced](../advanced/index.md) for deeper configuration on custom logging and CPU-heavy callback executors.

<!-- synthesized-for: 3.10.2 -->
