# Main Patterns

These are common recipes for everyday asset workflows using `cascade-cms-rest` 3.10.2. Every recipe below assumes the following shared setup:

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation, publishInformation
from cascade_cms.utils.failures import FailureCategory
from cascade_cms.utils.extension import script_log

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="folder")
page_a = IdentifierType(identifier="1234567890abcdef1234567890abcdef", asset_type="page")
page_b = Path(path="/_folder/index", asset_type="page", site_name="default")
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

A read operation returns a dynamic `Asset` wrapper containing the inner asset dictionary and methods like `get_page_configuration`. Passing `Asset` to `submit_requests` provides type hints for the returned results.

---

## Edit and save

```python
def rewrite(asset: Asset) -> Asset:
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(page_a, lambda res: res)
    results = cascade.submit_requests()

for failure in results.failed:
    print(f"Failed on step {failure.step} ({failure.step_name}): {failure.message}")
```

The `edit` step uses the asset's own id, path, and site fields from the payload or preceding node to address the update request. Checked results can be inspected via `.success` and `.failed` on the returned `ChainResults`.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a)
    cascade.operations.publish(page_b, payload=publishInformation(unpublish=False))
    results = cascade.submit_requests()
```

You can pass a `publishInformation` payload configured with parameters like `unpublish` to customize how the publish request behaves.

---

## Search

```python
search_payload = SearchInformation(
    site_name="default",
    search_terms="news",
    search_fields=["title", "summary"],
    search_types=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for match in results.success:
    for element in match.elements:
        print(element)
```

`SearchInformation` and `ListElements` (imported from `cascade_cms.cmstypes`) define the search criteria and parse the returned search results respectively.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(page_a, lambda res: res).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success count: {len(results.success)}, Failures: {len(results.failed)}")
for failure in results.failed:
    print(f"Identifier {failure.identifier} failed with {failure.category}: {failure.message}")
```

Passing a sequence of identifiers to operations fans out the work into independent `ChainGroup` chains running concurrently.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

for failure in results.failed:
    if failure.category == FailureCategory.CASCADE:
        print(f"CMS rejected request: {failure.message}")
    elif failure.category == FailureCategory.NETWORK:
        print(f"Network error: {failure.message}")
    elif failure.category == FailureCategory.LIBRARY:
        print(f"Library error: {failure.message}")
    elif failure.category == FailureCategory.CALLBACK:
        print(f"Callback exception: {failure.message}")
```

Setting `exit_on_failure=False` allows embedding the runner in longer-lived processes (such as MCP servers) where exceptions should not immediately exit the script, letting you inspect `FailureCategory` values (`CASCADE`, `NETWORK`, `LIBRARY`, `CALLBACK`).

---

## Script logging

```python
with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch synchronization script.")
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Batch synchronization completed.")
```

The global `script_log` helper (imported from `cascade_cms.utils.extension`) can be called throughout your scripts to write custom notes directly to the library's active run logs.

<!-- synthesized-for: 3.10.2 -->
