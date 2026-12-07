# Core Concepts

Every Cascade CMS REST script is built from a cohesive set of abstractions: a session context manager that coordinates your work, an operations builder that lets you declare what you want to do, operation chains that sequence those requests, explicit batch submission, and structured results returned as values rather than raised as errors.

---

## The session entry point

The `Cascade` class (also importable as `CascadeWrapperBase`) serves as the context-manager entry point that ties together the logger, REST driver, and Operations builder for a single script or session. Failure handling is owned by this context manager: a `CascadeError`, network error, or library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At exit, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code, meaning code written after the `with` block does NOT run. You can pass `exit_on_failure=False`—such as when embedding this in a longer-lived process like an MCP server—so that `__exit__` never raises and results stay available to the caller as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade
from cascade_cms.wrapper import EnvironmentVars

environment_variables: EnvironmentVars = {
    "SERVER": "cascade.example.com",
    "API_KEY": "your-api-key",
    "CASCADE_URL": "http://cascade.example.com:8080/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
def __init__(environment_variables: EnvironmentVars, exit_on_failure: bool = True, verbose: bool = False, logfile: str | None = None) -> None
```

| Environment Key | Description |
| :--- | :--- |
| `SERVER` | The hostname or IP address of the Cascade CMS server. |
| `API_KEY` | The authentication token used to communicate with the Cascade CMS REST API. |
| `CASCADE_URL` | The full base URL for the Cascade CMS REST API endpoint. |

* `environment_variables`: A dictionary containing the required connection settings (`EnvironmentVars`).
* `exit_on_failure`: When `True` (default), exiting the context with any recorded chain failure causes the script to exit with a non-zero exit code.
* `verbose`: Enables verbose per-request debugging output when set to `True`.
* `logfile`: Optional custom file path to write operation logs to.

---

## Operations

The operations builder (`Operations`) lets you start building a new chain with every method call. Instead of executing immediately and returning a result, each method call starts a new `OperationChain` and returns it, allowing you to chain further `.then()` or operation calls onto it.

| Method | Description |
| :--- | :--- |
| `read` | Read an asset by its identifier or path. |
| `edit` | Start a chain with POST `edit` saving one or more modified assets. |
| `delete` | Delete an asset. |
| `create` | Create a new asset from a payload. |
| `copy` | Copy an asset to a new container or name. |
| `move` | Move an asset to a new container. |
| `publish` | Publish an asset. |
| `search` | Search for assets matching criteria. |
| `checkIn` | Check in a checked-out asset with an optional comment. |
| `checkOut` | Check out an asset for editing. |
| `listSites` | List available sites in the CMS. |
| `readAudits` | Read audit logs based on parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site. |
| `readAccessRights` | Read access control lists for an asset. |
| `editAccessRights` | Update access control lists for an asset. |
| `readWorkflowSettings` | Read workflow configurations for an asset. |
| `editWorkflowSettings` | Update workflow configurations for an asset. |
| `listMessages` | List inbox messages. |
| `markMessage` | Mark an inbox message with a state. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Update a user preference. |
| `readWorkflowInformation` | Read active workflow information for an asset. |
| `performWorkflowTransition` | Perform a workflow transition action. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain (`OperationChain`) is an ordered list of steps consisting of requests and callbacks. Each step receives the previous step's result. Nothing executes until the batch is explicitly submitted via `submit_requests()`. If a callback returns `None`, it is treated as a side effect and the previous result carries through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType, Path

def report(asset):
    print(asset)
    return asset

page_a = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `.edit()` method accepts an asset, a list of assets, or a callable producing an asset or list of assets from the previous node's result. The callable form is the usual pattern when chaining from a `read` operation, allowing you to transform the retrieved asset and save it back. The edited asset's identity is determined directly from the asset's own id, path, and site fields.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def rewrite(asset):
    return asset

page_a = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers rather than a single identifier, it fans out into one independent chain per identifier (`ChainGroup`). Any subsequent `.then()` or operation calls are applied to every chain in the group. Chains run concurrently while the steps within each individual chain stay strictly sequential. One chain failing does not halt or affect any other chain in the batch.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

page_a = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
page_b = IdentifierType(identifier="87654321-4321-6789-4321-876543210987", asset_type="page")

with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_a, page_b]).then(lambda a: a)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` collection containing one result per chain in creation order, along with computed `.success` and `.failed` lists. A failure record (`ChainFailure`) names the exact step, node type, category, and error message where a chain stopped. Chains stop at the first failure and return the error object directly as-is without raising exceptions or requiring `try/except` blocks for routine API errors.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests()

    for success_result in results.success:
        print("Success:", success_result)

    for failure in results.failed:
        print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The `script_log` helper allows you to write custom notes directly into the run's operation log. It can be called from anywhere within an active session. If called outside a session, it safely no-ops, and all logged data automatically redacts sensitive values like API keys.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom batch asset processing routine.")
```

---

## Identifiers

Assets in Cascade CMS can be addressed in two primary ways: by their unique UUID identifier and asset type (`IdentifierType`), or by their site name and path (`Path`). You can build identifier objects from raw dictionary structures returned by API responses using the parsing helper functions.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
identifier = to_identifier(raw_data)

path_obj = Path(path="/index", asset_type="page", site_name="Default")
```

---

## Next Steps

Check out [Examples](../examples/main-patterns.md) for practical, task-oriented recipes and [Advanced](../advanced/index.md) for detailed logging configuration and CPU-heavy callback handling.

<!-- synthesized-for: 3.10.2 -->
