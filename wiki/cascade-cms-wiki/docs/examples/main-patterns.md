# Main Patterns

These are common task-oriented recipes for everyday asset workflows using `cascade-cms-rest`.

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="folder")
page_a = Path(asset_type="page", path="/_general/index", site_name="default")
page_b = Path(asset_type="page", path="/_general/about", site_name="default")
```

---

## Read a single asset

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

for asset in results.success:
    print(asset.internal_type)
```

A read operation retrieves the asset from Cascade CMS, returning it wrapped in an `Asset` object when requested through `submit_requests(Asset)`.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite)
    results = cascade.submit_requests()

for failure in results.failed:
    print(f"Failed step {failure.step_name}: {failure.message}")
```

The edit step automatically uses the payload or asset's own fields to build its per-request identifier and save modifications back to the CMS.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

Pass a `publishInformation` payload to control unpublish settings, or omit it to use default behavior.

---

## Search

```python
from cascade_cms.cmstypes import SearchInformation

search_payload = SearchInformation(siteName="default", searchTerms="welcome")

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for result in results.success:
    print(result.elements)
```

The search payload uses `SearchInformation` imported from `cascade_cms.cmstypes` and returns elements contained in a `ListElements` result type.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(page_a, rewrite).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
for failure in results.failed:
    print(f"Failed identifier {failure.identifier}: {failure.message}")
```

Passing a sequence of identifiers to operations like read or publish automatically fans out the work into independent chains.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

for failure in results.failed:
    if failure.category == "CASCADE":
        print(f"API rejected request: {failure.message}")
    elif failure.category == "NETWORK":
        print(f"Network error: {failure.message}")
    elif failure.category == "LIBRARY":
        print(f"Library error: {failure.message}")
    elif failure.category == "CALLBACK":
        print(f"Callback exception: {failure.message}")
```

Keeping the process alive with `exit_on_failure=False` is useful in longer-lived processes like MCP servers, allowing you to inspect `FailureCategory` values (`CASCADE`, `NETWORK`, `LIBRARY`, `CALLBACK`).

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch synchronization")
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Batch synchronization complete")
```

The `script_log` helper can be called directly from anywhere in your script to inject custom notes into the run's log.

<!-- synthesized-for: 3.10.2 -->
