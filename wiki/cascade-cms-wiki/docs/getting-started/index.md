# Getting Started

`cascade-cms-rest` is a typed async Python REST client for
[Hannon Hill Cascade CMS](https://www.hannonhill.com/products/cascade-cms/).
It wraps the Cascade REST API in a context-manager entry point with
chainable operations, batch execution, and structured failure handling.

Install from PyPI:

```bash
pip install cascade-cms-rest
```

---

## Your first script

Import the `Cascade` context manager and a CMS type, then supply your
instance credentials:

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset, IdentifierType
from cascade_cms.wrapper import EnvironmentVars

env: EnvironmentVars = {
    "SERVER": "my-site",
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://your-cascade-instance.com",
}

page_id = IdentifierType(id="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")
```

`EnvironmentVars` is a `TypedDict` — all three keys are required. `SERVER`
is a label used in log output and logfile names, not a network address.
`CASCADE_URL` is the bare base URL of your instance; the library appends
`/api/v1` itself.

Assets are addressed with an `IdentifierType` (an id plus the asset type) or a
`Path` (a site plus a path), never a bare string.

Open a session with the context manager:

```python
with Cascade(env) as cascade:
    cascade.operations.read(page_id)
    results = cascade.submit_requests(Asset)

for asset in results.success:
    print(asset.internal_type)
```

The `with` block manages the session lifecycle. Calls on `cascade.operations`
only queue work; `cascade.submit_requests()` runs everything queued so far as a
batch. See
[Python context managers](https://docs.python.org/3/reference/datamodel.html#context-managers)
for background.

---

## Operation chains

The library's primary pattern chains multiple operations on the same asset:

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset

def update_keywords(asset: Asset) -> Asset:
    asset.keywords = "cms, cascade, updated"
    return asset

with Cascade(env) as cascade:
    (
        cascade.operations
        .read(page_id)
        .edit(update_keywords)
        .publish(page_id)
    )
    results = cascade.submit_requests()
```

Each call to `.read()`, `.edit()`, `.publish()`, etc. returns an
`OperationChain` — nothing executes until you call `cascade.submit_requests()`.
This lets you describe the full workflow before any network requests are made.
`.edit()` takes the previous step's result (here, the `Asset` that was read)
and saves whatever asset your callback returns.

---

## What happens on failure

If any operation in the chain fails, the failure is recorded on the returned
`ChainResults` and the remaining steps in that chain are skipped. Other
chains in the batch are unaffected.

```python
with Cascade(env, exit_on_failure=False) as cascade:
    cascade.operations.read(page_id)
    results = cascade.submit_requests(Asset)

if results.failed:
    for failure in results.failed:
        print(f"[{failure.category}] {failure.message}")
```

By default `Cascade` exits the script with a non-zero code when a chain fails,
so code after the `with` block doesn't run; `exit_on_failure=False` (above)
lets you inspect `results.failed` yourself. See
[Result Handling](./result-handling.md) for full details on `.success`,
`.failed`, and failure classification.

---

## Bulk operations

Pass a list of identifiers to run the same chain across multiple assets:

```python
page_ids = [
    IdentifierType(id="e868f539ac1001062cfa029c4c5df4d1", asset_type="page"),
    IdentifierType(id="e868f539ac1001062cfa029c4c5df4d2", asset_type="page"),
    IdentifierType(id="e868f539ac1001062cfa029c4c5df4d3", asset_type="page"),
]

with Cascade(env, exit_on_failure=False) as cascade:
    cascade.operations.read(page_ids)
    results = cascade.submit_requests(Asset)

print(f"{len(results.success)} succeeded, {len(results.failed)} failed")
```

The library creates one independent chain per identifier. Failures in one
chain do not cancel others.

---

## Further reading

- [Result Handling](./result-handling.md) — `.success`, `.failed`, `classify_failure`
- [Version History](./version-history.md) — changes from older versions
- [Core Concepts](../core-concepts/index.md) — `Cascade` class, `EnvironmentVars`, operations
- [Examples](../examples/main-patterns.md) — read, edit, publish, search, bulk patterns
