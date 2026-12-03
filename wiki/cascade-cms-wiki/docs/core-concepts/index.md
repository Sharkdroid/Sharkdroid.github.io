# Core Concepts

Every script in `cascade-cms-rest` is built from a few interconnected pieces: a single session manager, an operations builder, operation chains that queue work until you are ready, explicit batch submission, and structured results returned as values. This page explains the mental model behind how these pieces fit together.

---

## The session entry point

The entry point for every script is the `Cascade` context manager (also importable under its alias `CascadeWrapperBase`). It ties together the logger, REST driver, and operations builder for a single script or session. Failure handling is owned by this context manager: at `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code, meaning code written after the `with` block does not run in that case. You can pass `exit_on_failure=False` when embedding the library in a longer-lived process (such as an MCP server) so that `__exit__` never raises and results stay available to the caller as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "myserver.example.com",
    "API_KEY": "my-api-key",
    "CASCADE_URL": "http://myserver.example.com:8080/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
Cascade(environment_variables: EnvironmentVars, exit_on_failure: bool = True, debug: bool = False, logfile: str | None = None)
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade CMS server hostname. |
| `API_KEY` | The REST API authentication key. |
| `CASCADE_URL` | The full base URL for the Cascade REST API. |

* `environment_variables`: A dictionary satisfying the `EnvironmentVars` typed dict containing your server, API key, and base URL.
* `exit_on_failure`: A boolean determining whether an unhandled chain failure exits the script with a non-zero code on context exit. Defaults to `True`.
* `debug`: A boolean enabling verbose logging and per-request detail. Defaults to `False`.
* `logfile`: An optional string specifying a custom path for the operation logfile.

---

## Operations

The operations builder (`cascade.operations`) provides a fluent interface for starting requests. Every method call on it starts a **new** `OperationChain` and returns it, allowing you to extend the chain with `.then()` or further operation calls rather than mutating a shared queue.

| Method | Description |
| :--- | :--- |
| `read` | Read an asset by its identifier or path. |
| `edit` | Save one or more modified assets via a POST request. |
| `delete` | Delete an asset. |
| `create` | Create a new asset from a payload. |
| `copy` | Copy an asset to a destination container. |
| `move` | Move an asset to a new container. |
| `publish` | Publish an asset. |
| `search` | Search for assets in a site. |
| `checkIn` | Check in a working copy asset with an optional comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List available sites. |
| `readAudits` | Read audit logs matching parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site. |
| `readAccessRights` | Read access control lists for an asset. |
| `editAccessRights` | Modify access control entries for an asset. |
| `readWorkflowSettings` | Read workflow settings for an asset. |
| `editWorkflowSettings` | Modify workflow settings for an asset. |
| `listMessages` | List user inbox messages. |
| `markMessage` | Mark an inbox message with a read/unread/flag status. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Save a single user preference. |
| `readWorkflowInformation` | Read active workflow information for an asset. |
| `performWorkflowTransition` | Perform a workflow transition. |

For full method signatures and parameters, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps—such as requests and callbacks—to be executed for a specific asset. Each step receives the previous step's result as its input. Crucially, nothing runs until you explicitly submit the request batch. If a callback returns `None`, it is treated as a side effect and the previous result carries through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Processed:", result)
    return None

with Cascade(environment_variables) as cascade:
    page_identifier = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_identifier).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts an asset, a list of assets, or a callable that produces an asset (or list of assets) from the previous node's result. The callable form is the most common pattern when chaining a read operation into a modification because it allows you to manipulate the fetched asset dynamically. The edited asset's identity is determined directly from its own id, path, and site fields.

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    page_identifier = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_identifier).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an operation that takes identifiers receives a list instead of a single identifier, it automatically fans out into one independent chain per identifier. Any subsequent calls like `.then()` or `.edit()` are applied to every chain in the group. Chains run concurrently, while the individual steps inside each chain remain strictly sequential. One chain's failure does not halt or affect any other chain.

```python
with Cascade(environment_variables) as cascade:
    page_ids = [
        IdentifierType(identifier="11111111-1111-1111-1111-111111111111", asset_type="page"),
        IdentifierType(identifier="22222222-2222-2222-2222-222222222222", asset_type="page")
    ]
    cascade.operations.read(page_ids).then(lambda asset: asset)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting a batch returns a `ChainResults` collection containing one result per chain in the exact order the chains were created. It features `.success` and `.failed` lists to easily inspect outcomes. Failures are captured as records naming the exact failing step and failure category, meaning callers never need to catch runtime exceptions or perform try/except blocks to process batch failures.

```python
with Cascade(environment_variables) as cascade:
    page_identifier = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_identifier)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure_record in results.failed:
        print("Failure at step", failure_record.step, ":", failure_record.message)
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a built-in script logging utility to record your own custom notes directly into the run's operation logfile. It can be called from anywhere during an active session; if called outside of a session, logs are safely discarded. Sensitive fields and secrets are automatically redacted.

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch asset migration process")
    page_identifier = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_identifier)
    results = cascade.submit_requests()
```

---

## Identifiers

You can address Cascade assets in two primary ways: by their unique UUID and asset type using `IdentifierType`, or by specifying a site and path using `Path`. When working with raw API responses containing dictionary representations of identifiers, helper functions like `to_identifier` and `to_identifiers` let you safely convert them into strongly typed identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_dict = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
parsed_id = to_identifier(raw_dict)

path_obj = Path(path="/index", asset_type="page", site_name="default")
```

---

## Next Steps

Check out [Examples](../examples/main-patterns.md) for task-oriented recipes and [Advanced](../advanced/index.md) for custom logging strategies and CPU-heavy callback parallelization.

<!-- synthesized-for: 3.10.2 -->
