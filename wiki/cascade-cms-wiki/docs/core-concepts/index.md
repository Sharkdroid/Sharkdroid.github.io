# Core Concepts

Every Cascade CMS script is built from a cohesive set of components that transition you from a setup session to chained operations, concurrent submission, and structured results. This page explains the pieces every script relies on and how they fit together: session → operations → chains → submit → results.

---

## The session entry point

The `Cascade` class is the context-manager entry point that ties together the logger, REST driver, and operations builder for a single script or session. Failure handling is owned by this context manager: a `CascadeError`, network error, or library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code, meaning code written after the `with` block does not run in that case. For long-lived processes (such as an MCP server), pass `exit_on_failure=False` so `__exit__` never raises and results stay available to the caller as values via `.success` and `.failed`. *(Note: `CascadeWrapperBase` is an alias of `Cascade`, but `Cascade` is the preferred canonical name.)*

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "cms.example.com",
    "API_KEY": "your-api-key",
    "CASCADE_URL": "http://cms.example.com:8080/api/v1",
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
class Cascade:
    def __init__(environment_variables: EnvironmentVars, exit_on_failure: bool = True, log_file: str | None = None, debug: bool = False) -> None
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The hostname or IP address of the Cascade CMS server. |
| `API_KEY` | The authentication token used to communicate with the Cascade API. |
| `CASCADE_URL` | The full base URL for the Cascade REST API endpoint. |

* `environment_variables`: A dictionary containing the required connection keys (`SERVER`, `API_KEY`, `CASCADE_URL`).
* `exit_on_failure`: A boolean flag determining whether the context manager exits the script with a non-zero status code if any chain fails. Defaults to `True`.
* `log_file`: An optional file path string to redirect the run's operation logs.
* `debug`: A boolean flag to enable verbose logging output. Defaults to `False`.

---

## Operations

The `Operations` class acts as a fluent builder for Cascade CMS REST API operations. Every method called on it starts a **new** `OperationChain` and returns it, allowing further `.then()` or operation calls to extend that chain rather than modifying a shared queue. Chains are collected until `submit_requests()` runs them all concurrently and clears them.

| Method | Description |
| :--- | :--- |
| `read` | Retrieve an asset or object by identifier or path. |
| `create` | Create a new asset using a payload. |
| `edit` | Save one or more modified assets via a POST request. |
| `delete` | Delete an asset with optional workflow and unpublish controls. |
| `copy` | Copy an asset to a destination container with a new name. |
| `move` | Move an asset to a new destination container. |
| `publish` | Publish or unpublish an asset. |
| `search` | Search for assets matching specific terms and fields within a site. |
| `checkIn` | Check in a working copy asset with an optional comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List all available sites in the CMS. |
| `readAudits` | Retrieve audit logs filtered by username, group, role, or date. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site configuration. |
| `readAccessRights` | Read access control entries for an asset. |
| `editAccessRights` | Edit access control entries for an asset. |
| `readWorkflowSettings` | Read workflow configurations and settings for an asset. |
| `editWorkflowSettings` | Modify workflow settings on an asset. |
| `listMessages` | List inbox messages for the current user. |
| `markMessage` | Mark an inbox message with a specific status. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Update a single user preference value. |
| `readWorkflowInformation` | Read active workflow information and step details for an asset. |
| `performWorkflowTransition` | Advance a workflow instance via an action transition. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An `OperationChain` represents an ordered list of steps (operations and callbacks) executed in sequence for one asset. Every `cascade.operations.<op>()` call starts a chain; `.then()` and any further operation calls append to *that* chain. Nodes run strictly in order, with each step receiving the previous node's result. A callback returning `None` is treated as a side effect, passing the previous result through unchanged. The chain stops at the first failure, ensuring results are always paired with the operation that produced them.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Result retrieved:", result)
    return None

with Cascade(environment_variables) as cascade:
    page_identifier = IdentifierType(identifier="12345678-1234-1234-1234-123456789abc", asset_type="page")
    cascade.operations.read(page_identifier).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` step accepts an asset, a list of assets, or a callable producing them from the previous node's result (such as a transform function following a `read`). The `edit` endpoint is addressed by the payload rather than an explicit identifier, using each asset's own id, path, and site fields to build its per-request identifier. The callable form is the usual pattern for reading an asset, modifying it, and saving it back.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType, Asset

def rewrite(asset: Asset) -> Asset:
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-1234-1234-123456789abc", asset_type="page")
    cascade.operations.read(page_id).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When a list of identifiers is passed to an operation, the library fans the call out into independent chains (Approach A)—one independent chain per identifier rather than one monolithic chain covering all of them. Any subsequent `.then()` or operation calls are applied to every chain in the resulting `ChainGroup`. Chains execute concurrently while the steps inside each individual chain remain strictly sequential. A failure in one chain does not stop or affect any other chain.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

with Cascade(environment_variables) as cascade:
    id_one = IdentifierType(identifier="11111111-1111-1111-1111-111111111111", asset_type="page")
    id_two = IdentifierType(identifier="22222222-2222-2222-2222-222222222222", asset_type="page")
    
    cascade.operations.read([id_one, id_two]).publish()
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` object containing one result per chain in chain-creation order. It provides `.success` (results from chains that completed successfully) and `.failed` (a list of `ChainFailure` objects detailing any errors) views. The walk stops at the first `CascadeError` or callback exception, returning that object or error as-is without raising exceptions inside the chain worker (callers do not need `try/except` blocks for routine API errors; errors are returned as values).

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure_item in results.failed:
        print(f"Failed at step {failure_item.step} with error: {failure_item.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The `script_log` helper allows you to write custom notes directly into the run's execution log file. It can be called from anywhere inside a session, and secrets are automatically redacted. Outside an active session context, logging calls are safely ignored.

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting custom batch asset processing migration.")
    cascade.operations.read(page_a)
    results = cascade.submit_requests()
```

---

## Identifiers

Assets in Cascade can be addressed in two primary ways: by an explicit identifier object containing a UUID and asset type, or by a path object referencing a site name and path string. You can use helper functions like `to_identifier` and `to_identifiers` to build valid `IdentifierType` objects from raw dictionaries returned by API responses.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-1234-1234-123456789abc", "type": "page"}
identifier_obj = to_identifier(raw_data)

path_obj = Path(path="/index", site_name="default", asset_type="page")
```

---

## Next Steps

Explore [Examples](../examples/main-patterns.md) for task-oriented recipes and [Advanced](../advanced/index.md) for custom logging setups and CPU-heavy callbacks.

<!-- synthesized-for: 3.10.2 -->
