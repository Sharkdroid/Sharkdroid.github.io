# Core Concepts

Every Cascade CMS REST script is built from a cohesive set of abstractions: a session object that manages the connection, an operations builder, operation chains that queue work until you explicitly submit them, and result values returned cleanly without forcing callers to handle exceptions for API-level failures. This page explains how these pieces fit together.

---

## The session entry point

The `Cascade` context manager (also importable under its alias `CascadeWrapperBase`) serves as the central entry point for your script, tying together the operation logger, the REST driver, and the operations builder into a single session. When the `with` block exits, `Cascade` automatically handles failure reporting and script lifecycle: with `exit_on_failure=True` (the default), any recorded failure ends the script immediately with a non-zero exit code so that code written after the block does not execute. For long-lived processes or embedding scenarios (such as an MCP server), you can pass `exit_on_failure=False` so that `__exit__` never raises and results remain fully accessible via `.success` and `.failed`.

```python
from cascade_cms import Cascade

env = {
    "SERVER": "myserver.com",
    "API_KEY": "12345678-abcd-ef01-2345-6789abcdef01",
    "CASCADE_URL": "http://myserver.com:8080/api/v1"
}

with Cascade(env) as cascade:
    pass
```

### Constructor

```python
Cascade(environment_variables: EnvironmentVars, exit_on_failure: bool = True)
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The hostname or IP address of the Cascade CMS server. |
| `API_KEY` | The authentication API key for accessing the Cascade CMS instance. |
| `CASCADE_URL` | The full base URL for the Cascade CMS REST API endpoints. |

* `environment_variables`: A dictionary containing the required keys specified in `EnvironmentVars`.
* `exit_on_failure`: A boolean flag determining whether the context manager exits the script with a non-zero status code if any chain fails. Defaults to `True`.

---

## Operations

Every method called on the operations builder (`cascade.operations`) starts a new, independent `OperationChain` and returns it immediately rather than executing the network request or returning a result. 

| Method | One-Line Description |
| :--- | :--- |
| `read` | Read asset details by identifier or path. |
| `create` | Create a new asset from a payload. |
| `edit` | Save one or more modified assets via a POST request. |
| `delete` | Delete an asset or assets. |
| `copy` | Copy an asset to a destination container. |
| `move` | Move an asset or assets to a new container. |
| `publish` | Publish or unpublish an asset. |
| `search` | Search assets in a site using terms and types. |
| `checkIn` | Check in a checked-out asset with an optional comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List all available sites. |
| `readAudits` | Read audit logs based on parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Perform a complete site copy operation. |
| `readAccessRights` | Read access control lists and entries for an asset. |
| `editAccessRights` | Modify access rights and ACL entries for an asset. |
| `readWorkflowSettings` | Read workflow configuration settings. |
| `editWorkflowSettings` | Modify workflow settings and definitions. |
| `listMessages` | List inbox messages. |
| `markMessage` | Mark an inbox message with a specific type. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Edit a user preference value. |
| `readWorkflowInformation` | Read active workflow information for an asset. |
| `performWorkflowTransition` | Transition an active workflow using an action. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain is an ordered sequence of steps consisting of REST operations and callback functions. Each step receives the output of the previous step as its input. Nothing runs until the batch is submitted via `submit_requests()`. If a callback returns `None`, it is treated as a side effect and the previous step's result carries through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(asset):
    print(asset)
    return asset

with Cascade(env) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `.edit()` operation accepts an asset, a list of assets, or a callable producing them from the previous node's result. The callable form is the usual pattern when updating existing assets, because it allows you to chain a `read`, apply transformations via `.then()`, and then pass the result directly to `.edit()`. The edited asset's per-request identifier is automatically built from its own internal id, type, and site fields.

```python
def rewrite(asset):
    return asset

with Cascade(env) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers, it automatically fans out into one independent operation chain per identifier (Approach A). Any subsequent `.then()` or operation calls are applied to every individual chain. Chains execute concurrently while the steps within each individual chain remain strictly sequential. A failure in one chain does not halt or affect any other chain.

```python
with Cascade(env) as cascade:
    cascade.operations.read([page_a, page_b, page_c]).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` container holding one result per chain in creation-order. It provides `.success` (results from chains that completed without error) and `.failed` (a collection of `ChainFailure` records naming the exact step and category where any failure occurred). Callers do not need to wrap execution in `try/except` blocks or perform isinstance checks for network or API errors; error conditions are returned as values.

```python
with Cascade(env) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)
    for failure_item in results.failed:
        print("Failure at step:", failure_item.step_name)
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

You can write your own custom log notes into the active execution log using the `script_log` utility. It can be called from anywhere inside a session context, automatically handles situations outside an active session, and ensures sensitive secrets are scrubbed.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting batch synchronization process.")
```

---

## Identifiers

You can address Cascade assets either by their unique UUID and asset type (`IdentifierType`) or by their site and path (`Path`). When processing API responses containing raw dictionary representations, helper utilities like `to_identifier` and `to_identifiers` can construct valid identifier objects for you.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
ident = to_identifier(raw_data)
```

---

## Next Steps

Explore [Examples](../examples/main-patterns.md) for practical, task-oriented code recipes, or check out [Advanced](../advanced/index.md) for advanced logging configuration and CPU-heavy callback parallelization.

<!-- synthesized-for: 3.10.2 -->
