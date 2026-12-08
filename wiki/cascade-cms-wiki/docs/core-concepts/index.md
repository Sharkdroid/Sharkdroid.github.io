# Core Concepts

Every Cascade CMS REST script is built around a cohesive model: a single session object coordinates your operations, builds independent operation chains, executes them concurrently upon submission, and returns results as values for you to inspect.

---

## The session entry point

The `Cascade` class is the central context-manager entry point that ties together the logger, REST driver, and Operations builder for a single script or session. (Note that `CascadeWrapperBase` is an alias of `Cascade`, but `Cascade` is the preferred canonical name.) When the `with` block exits, failure handling is automatically managed: with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code so that code written after the `with` block does not run. You can pass `exit_on_failure=False` when embedding the library in a longer-lived process (such as an MCP server) so that `__exit__` never raises, leaving results available to the caller as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "myserver.example.com",
    "API_KEY": "abc123xyz",
    "CASCADE_URL": "http://myserver.example.com:8080/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
def __init__(self, environment_variables: EnvironmentVars, *, log_dir: str | None = None, debug: bool = False, exit_on_failure: bool = True) -> None:
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade CMS server hostname or IP address. |
| `API_KEY` | The authentication API key provided by Cascade. |
| `CASCADE_URL` | The base URL endpoint for the Cascade REST API. |

* `log_dir`: Optional directory path where operation and log files will be saved.
* `debug`: Enables verbose per-request logging details when set to `true`.
* `exit_on_failure`: Automatically exits the script with a non-zero status code if any chain fails (`true` by default).

---

## Operations

The operations builder (`cascade.operations`) provides a fluent interface for starting tasks. Every method called on it starts a **new** `OperationChain` and returns it immediately rather than executing it or returning a result, allowing you to chain further steps onto it.

| Method | Description |
| :--- | :--- |
| `read` | Reads an asset or list of assets. |
| `create` | Creates a new asset from a payload. |
| `edit` | Saves modifications to one or more assets. |
| `delete` | Deletes an asset. |
| `copy` | Copies an asset to a new container. |
| `move` | Moves an asset to a new container. |
| `publish` | Publishes an asset. |
| `search` | Searches for assets matching criteria. |
| `checkIn` | Checks in an asset with a comment. |
| `checkOut` | Checks out an asset, creating a working copy. |
| `listSites` | Lists available sites. |
| `readAudits` | Reads audit logs. |
| `listSubscribers` | Lists asset subscribers. |
| `siteCopy` | Copies an entire site. |
| `readAccessRights` | Reads access control settings. |
| `editAccessRights` | Updates access control lists. |
| `readWorkflowSettings` | Reads workflow configurations. |
| `editWorkflowSettings` | Updates workflow configurations. |
| `listMessages` | Lists inbox messages. |
| `markMessage` | Marks an inbox message status. |
| `deleteMessage` | Deletes an inbox message. |
| `readPreferences` | Reads user preferences. |
| `editPreference` | Updates a user preference. |
| `readWorkflowInformation` | Reads active workflow information. |
| `performWorkflowTransition` | Advances a workflow via an action transition. |

For full method signatures and parameter details, refer to [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain is an ordered sequence of steps consisting of REST operations and local callbacks. Each step receives the exact result produced by the previous step. No requests are actually transmitted until the batch is explicitly submitted. If a callback returns `None`, it is treated as a side effect and the previous result carries through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Processed:", result)
    return result

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts a payload, a list of assets, or a callable mapping function. When you pass a callable (the usual pattern for transforming fetched data), it is invoked dynamically with the previous node's result when the chain runs—allowing patterns like `read → then(transform) → edit` to modify and persist assets safely. The asset's own identifier fields determine how the edit request is addressed.

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an operation that accepts identifiers receives a list, the library automatically fans out the call into one independent operation chain per identifier (Approach A). Any subsequent `.then()` or operation calls are applied to every individual chain. Chains execute concurrently while steps within each chain remain strictly sequential. A failure in one asset's chain is isolated and does not halt or fail any other chains in the batch.

```python
with Cascade(environment_variables) as cascade:
    page_ids = [page_a, page_b]
    cascade.operations.read(page_ids).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` collection containing one result per chain in the exact order the chains were created. It provides `.success` and `.failed` properties to separate successful outcomes from errors. A failure is represented as a `ChainFailure` object specifying the exact step and category where execution stopped. Walk through results or inspect failure attributes directly instead of wrapping calls in try/except blocks or checking types manually.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests()

    for item in results.success:
        print("Success:", item)
    for failure in results.failed:
        print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a built-in helper utility (`script_log`) for writing custom log entries directly into the active session logfile. It can be called from anywhere within a script, gracefully handles being invoked outside an active session, and automatically redacts sensitive data like credentials or API keys.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom batch asset verification process.")
```

---

## Identifiers

Assets can be referenced either by their unique identifier and type using `IdentifierType`, or via site and path information using `Path`. When working with raw API responses containing dictionaries (such as folder children), you can use `to_identifier` and `to_identifiers` to safely build validated identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

ident = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
path_ref = Path(path="/index", asset_type="page", site_name="default")
parsed = to_identifier({"id": "12345678-1234-5678-1234-567812345678", "type": "page"})
```

---

## Next Steps

Check out [Examples](../examples/main-patterns.md) for task-oriented recipes and [Advanced](../advanced/index.md) for custom logging setups and CPU-heavy callback handling.

<!-- synthesized-for: 3.10.2 -->
