# Core Concepts

Every Cascade CMS REST script is built around a unified mental model: a single session context manager (`Cascade`) manages your connection and logging, an operations builder (`cascade.operations`) queues your work, operation chains sequence steps together, `submit_requests()` executes everything concurrently, and values are returned directly for inspection.

---

## The session entry point

The primary entry point for any script is the `Cascade` class, which ties together the logger, REST driver, and Operations builder for a single session. (Note that `CascadeWrapperBase` is an alias of `Cascade`, though `Cascade` is preferred.) Failure handling is owned by this context manager rather than the caller: a `CascadeError`, a network error, or a library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code, meaning code written after the `with` block does not run in that case. For long-lived processes like an MCP server, pass `exit_on_failure=False` so `__exit__` never raises and results stay available to the caller as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "cms.example.com",
    "API_KEY": "your-api-key",
    "CASCADE_URL": "http://cms.example.com/api/v1"
}

with Cascade(environment_variables, exit_on_failure=True) as cascade:
    pass
```

### Constructor

```python
class Cascade:
    def __init__(environment_variables: EnvironmentVars, *, exit_on_failure: bool = True, log_directory: str | None = None, debug: bool = False, network_debug: bool = False, request_timeout: float | None = None) -> None
```

| Key | Description |
| --- | --- |
| `SERVER` | The hostname or IP address of the Cascade CMS server. |
| `API_KEY` | The authentication API key for the Cascade CMS instance. |
| `CASCADE_URL` | The base URL endpoint for the Cascade CMS REST API. |

* `environment_variables`: A dictionary satisfying `EnvironmentVars` containing the required server and authentication keys.
* `exit_on_failure`: A boolean determining whether an unhandled chain failure terminates the process with a non-zero exit code upon exiting the context manager.
* `log_directory`: An optional directory path where the operation logger writes run files.
* `debug`: A boolean flag enabling verbose debug output.
* `network_debug`: A boolean flag enabling detailed network logging.
* `request_timeout`: An optional floating-point timeout value for HTTP requests.

---

## Operations

The operations builder (`cascade.operations`) acts as a fluent entry point for all Cascade CMS REST API operations. Every method called on it starts a new `OperationChain` and returns it rather than executing immediately, allowing further `.then()` and operation calls to extend that chain.

| Method | Description |
| --- | --- |
| `read` | Read an asset by its identifier or path. |
| `edit` | Save one or more modified assets using a POST edit request. |
| `delete` | Delete an asset with specified deletion parameters. |
| `create` | Create a new asset using a `NewAsset` payload. |
| `copy` | Copy an asset to a new destination container. |
| `move` | Move an asset to a new destination container. |
| `publish` | Publish or unpublish an asset. |
| `search` | Search for assets across a site using search criteria. |
| `checkIn` | Check in a working copy with an optional comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List available sites in Cascade. |
| `readAudits` | Read audit logs matching specified audit parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site. |
| `readAccessRights` | Read access control entries for an asset. |
| `editAccessRights` | Modify access control entries for an asset. |
| `readWorkflowSettings` | Read workflow settings for an asset. |
| `editWorkflowSettings` | Modify workflow settings for an asset. |
| `listMessages` | List inbox messages. |
| `markMessage` | Mark an inbox message with a specific type. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Edit a specific user preference. |
| `readWorkflowInformation` | Read active workflow information for an asset. |
| `performWorkflowTransition` | Perform a workflow transition action. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain is an ordered sequence of steps consisting of operations and callbacks. Each step receives the result of the previous step, and execution remains deferred until the batch is explicitly submitted via `submit_requests()`. If a callback returns `None`, it is treated as a side effect and the previous result carries through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType, AssetTypes
import uuid

page_id = IdentifierType(identifier=uuid.UUID("01234567-89ab-cdef-0123-456789abcdef"), asset_type="page")

def report(asset):
    print(f"Inspected asset: {asset}")
    return None

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts an asset, a list of assets, or a callable producing an asset or list of assets from the previous step's result. The callable pattern is the most common approach because it integrates seamlessly into a pipeline like `read → then(transform) → edit`, where the transformation receives the fetched asset and returns the modified version for saving. The edited asset's identity and path are determined directly from the asset object itself.

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers rather than a single value, the library automatically fans the request out into a `ChainGroup` containing one independent chain per identifier. Any subsequent `.then()` or operation calls are applied to every chain in the group. The chains execute concurrently while maintaining strict sequential order within each individual chain, meaning a failure in one asset's chain does not halt or affect any other chain in the batch.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_id_1, page_id_2]).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Calling `submit_requests()` returns a `ChainResults` object containing one result per chain in the exact order the chains were created. It provides `.success` (a list containing results from successful chains) and `.failed` (a list containing `ChainFailure` records for any chains that encountered an error). Chains stop at their first failure without raising exceptions during walk execution, meaning callers inspect returned objects or failure lists directly rather than wrapping steps in `try/except` blocks.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id)
    results = cascade.submit_requests()

for success_result in results.success:
    print("Success:", success_result)

for failure in results.failed:
    print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The `script_log` helper allows you to write custom notes and status messages directly into the run's operation log. It can be called from anywhere within your script; if called outside an active `Cascade` session, it handles the output safely, and sensitive information or secrets are automatically redacted by the logger framework.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom batch data preparation process.")
```

---

## Identifiers

Assets in Cascade CMS can be addressed in two primary ways: by their unique UUID along with their asset type (using `IdentifierType`), or by their site name and path (using `Path`). When working with raw dictionary responses from the API, utility functions like `to_identifier` and `to_identifiers` can convert raw mappings into proper identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers
import uuid

# Addressing by id and type
ident = IdentifierType(identifier=uuid.UUID("01234567-89ab-cdef-0123-456789abcdef"), asset_type="page")

# Addressing by path
path_obj = Path(path="/folder/subfolder/page", asset_type="page", site_name="default")

# Converting raw API dicts
raw_dict = {"id": "01234567-89ab-cdef-0123-456789abcdef", "type": "page"}
parsed_ident = to_identifier(raw_dict)
```

---

## Next Steps

For practical, task-oriented scripts and recipes, check out [Examples](../examples/main-patterns.md). To learn more about logging configuration and CPU-heavy callback execution, explore [Advanced](../advanced/index.md).

<!-- synthesized-for: 3.10.2 -->
