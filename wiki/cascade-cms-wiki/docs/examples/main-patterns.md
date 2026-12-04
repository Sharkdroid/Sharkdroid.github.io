# Main Patterns

These are common recipes for everyday asset workflows using cascade-cms-rest version 3.10.2. Every recipe below assumes the following shared setup:

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

page_a = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_b = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")
old_page = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d2", asset_type="page")
```

---

## Read a single asset

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)

for asset in results.success:
    print(asset.internal_type)
```

A read operation returns a dynamic `Asset` wrapper around the raw JSON payload. Accessing the successful results allows you to inspect and use the asset's data directly.

---

## Edit and save

```python
def rewrite(asset):
    asset._data["keywords"] = "updated"
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(rewrite)
    results = cascade.submit_requests()

for failure in results.failed:
    print(failure.message)
```

The edit step automatically uses the asset's own id/path/site fields from the previous step to determine which asset to save. Any failures encountered during execution can be inspected via `results.failed`.

---

## Publish

```python
def rewrite(asset):
    asset._data["keywords"] = "updated"
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(rewrite).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You pass a `publishInformation` payload to the publish step when you need to configure options such as `unpublish`; otherwise, calling `.publish()` without arguments uses its default behavior.

---

## Search

```python
from cascade_cms.cmstypes import SearchInformation

search_payload = SearchInformation(
    siteName="default",
    searchTerms="news",
    searchFields=["title", "keywords"],
    searchTypes=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for element in results.success[0].elements:
    print(element)
```

The search payload is a `SearchInformation` instance imported from `cascade_cms.cmstypes`, and the search results are returned as `ListElements` containing the matching elements.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

def rewrite(asset):
    asset._data["keywords"] = "bulk-updated"
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(rewrite).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success count: {len(results.success)}, Failure count: {len(results.failed)}")
for failure in results.failed:
    print(f"Failed step {failure.step_name}: {failure.message}")
```

Passing a list of identifiers to a read, publish, or other operation automatically fans the request out into a `ChainGroup` of independent, concurrently-executed chains, one per identifier.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)

for failure in results.failed:
    if failure.category == FailureCategory.CASCADE:
        print(f"API rejected request: {failure.message}")
    elif failure.category == FailureCategory.NETWORK:
        print(f"Network error: {failure.message}")
    elif failure.category == FailureCategory.LIBRARY:
        print(f"Library error: {failure.message}")
    elif failure.category == FailureCategory.CALLBACK:
        print(f"Callback exception: {failure.message}")
```

Passing `exit_on_failure=False` to `Cascade` prevents the context manager from raising an error on exit, allowing you to keep a process alive while inspecting failure categories (`CASCADE`, `NETWORK`, `LIBRARY`, and `CALLBACK`) from `FailureCategory`.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch asset processing")
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Finished batch asset processing")
```

The `script_log` helper instance can be imported from `cascade_cms.utils.extension` and called from anywhere in your script to append notes to the run's log.

<!-- synthesized-for: 3.10.2 -->
