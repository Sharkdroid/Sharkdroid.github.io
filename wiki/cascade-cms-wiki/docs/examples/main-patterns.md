# Main Patterns

These are common recipes for everyday asset workflows using version 3.10.2 of the `cascade-cms-rest` library, assuming the shared setup below:

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation, publishInformation
from cascade_cms.utils.failures import FailureCategory

environment_variables = {
    "SERVER": "prod",
    "API_KEY": "your-api-key-here",
    "CASCADE_URL": "https://cascade.example.com/api/v1",
}

page_a = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_b = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")
old_page = Path(path="/old-page", asset_type="page", site_name="default")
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

A read returns an `Asset` wrapper instance containing the underlying asset dictionary, accessed via successful result iteration.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(page_a)
    results = cascade.submit_requests()

for failure in results.failed:
    print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

The edit step automatically identifies the asset to save using the modified asset payload or identifier passed to it in the chain.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a, publishInformation(unpublish=False))
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You pass a `publishInformation` payload when you need to configure options such as unpublishing behavior; otherwise, calling `publish()` alone uses defaults.

---

## Search

```python
search_payload = SearchInformation(
    site_name="default",
    search_terms="news",
    search_fields=["title"],
    search_types=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for match in results.success:
    print(match.elements)
```

The search payload (`SearchInformation`) uses `site_name`, `search_terms`, `search_fields`, and `search_types`, returning a `ListElements` container imported from `cascade_cms.cmstypes`.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(page_a).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
for failure in results.failed:
    print(f"Identifier {failure.identifier} failed: {failure.message}")
```

Passing a sequence of identifiers to operations like `read()` fans the execution out into independent `OperationChain` instances managed by a `ChainGroup`.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)

for failure in results.failed:
    if failure.category == FailureCategory.CASCADE:
        print(f"Cascade API error: {failure.message}")
    elif failure.category == FailureCategory.NETWORK:
        print(f"Network error: {failure.error}")
    elif failure.category == FailureCategory.LIBRARY:
        print(f"Library error: {failure.error}")
    elif failure.category == FailureCategory.CALLBACK:
        print(f"User callback exception: {failure.error}")
```

Setting `exit_on_failure=False` keeps long-lived processes like MCP servers alive, allowing you to categorize failures into `CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK`.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch synchronization process.")
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Batch synchronization completed.")
```

The script logging helper `script_log` can be called from anywhere in your custom modules or script logic to record custom notes into the run's logfile.

<!-- synthesized-for: 3.10.2 -->
