# Main Patterns

These are common recipes for everyday asset workflows using version 3.10.2 of the `cascade-cms-rest` library. Every recipe below assumes this shared setup:

```python
from cascade_cms.cmstypes import Asset, IdentifierType, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://cascade.example.com:8443/api/v1/",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_a = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_b = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")
```

---

## Read a single asset

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)
    for asset in results.success:
        print(asset.get("name"), asset.get("path"))
```

A read operation retrieves a dynamic `Asset` wrapper around the raw CMS payload when submitted with `Asset` as the result type. The returned `Asset` allows reading fields using its `.get()` method.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a)
    results = cascade.submit_requests()
    for failure in results.failed:
        print(f"Failed to edit {failure.identifier}: {failure.message}")
```

The `edit` step uses the asset's own id, path, and site fields from the payload or the previous node to address the endpoint. Chain results separate successful executions from failures so you can inspect error messages directly.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You can pass an optional `publishInformation` payload to control unpublishing behavior during a publish step, or call `publish()` on its own.

---

## Search

```python
with Cascade(environment_variables) as cascade:
    search_payload = SearchInformation(
        siteName="default",
        searchTerms="news",
        searchFields=["name", "title"],
        searchTypes=["page"]
    )
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()
    for res in results.success:
        for element in res.elements:
            print(element.identifier)
```

The search payload uses `SearchInformation` and returns a `ListElements` container of matching items, both imported directly from `cascade_cms.cmstypes`.

---

## Bulk operations

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_a, page_b]).then(rewrite).edit(rewrite).publish([page_a, page_b])
    results = cascade.submit_requests()
    print(f"Success count: {len(results.success)}, Failures: {len(results.failed)}")
    for failure in results.failed:
        print(f"Chain {failure.chain_index} failed at step {failure.step}: {failure.message}")
```

Passing a sequence of identifiers to a read, publish, or other operation automatically fans the request out into independent parallel chains.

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
        elif failure.category == "LIBRARY":
            print(f"Library error: {failure.message}")
        elif failure.category == "CALLBACK":
            print(f"User code raised an exception: {failure.message}")
```

Setting `exit_on_failure=False` on `Cascade` allows embedding the library in a longer-lived process like an MCP server without raising an exception at exit. The categories (`CASCADE`, `NETWORK`, `LIBRARY`, and `CALLBACK`) classify exactly where and why a chain stopped.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch asset migration")
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Finished batch asset migration")
```

The `script_log` helper instance can be called directly to add custom notes and trace information into the library's active log file and console output.

<!-- synthesized-for: 3.10.2 -->
