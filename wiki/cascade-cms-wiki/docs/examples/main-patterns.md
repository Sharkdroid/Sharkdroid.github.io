# Main Patterns

These are common task-oriented recipes for everyday asset workflows using `cascade-cms-rest` version 3.10.2.

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://cascade.example.com/api/v1",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_a = Path(path="/folder/page-a", asset_type="page", site_name="Default")
page_b = Path(path="/folder/page-b", asset_type="page", site_name="Default")
```

---

## Read a single asset

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

asset = results.success[0]
print(asset.get("name"), asset.internal_type)
```

A read operation retrieves the asset payload wrapped in an `Asset` object, which provides dynamic accessors like `.get()`.

---

## Edit and save

```python
def update_asset(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(update_asset).edit(page_a)
    results = cascade.submit_requests()

for fail in results.failed:
    print(fail.step_name, fail.message)
```

The edit step automatically targets the asset derived from the previous steps in the chain, saving modifications produced by intermediate callbacks.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(update_asset).edit(page_a).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You pass an optional `publishInformation` payload only when custom unpublish settings are needed; otherwise, calling `.publish()` directly triggers a standard publish step.

---

## Search

```python
search_payload = SearchInformation(
    site_name="Default",
    search_terms="news",
    search_fields=["title", "summary"],
    search_types=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for match in results.success[0].elements:
    print(match)
```

The search recipe uses `SearchInformation` from `cascade_cms.cmstypes` to query items, returning a `ListElements` result container containing matching `IdentifierType` entries.

---

## Bulk operations

```python
identifiers = [
    IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page"),
    IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d1", asset_type="page"),
]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(update_asset).edit(identifiers).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
for failure in results.failed:
    print(failure.identifier, failure.message)
```

Passing a sequence of identifiers to operations fans out the pipeline into independent chains processed concurrently.

---

## Handling failures by category

```python
with Cascade(environment_variables) as cascade, Cascade(environment_variables, exit_on_failure=False) as safe_cascade:
    safe_cascade.operations.read(page_a)
    results = safe_cascade.submit_requests()

    for failure in results.failed:
        if failure.category == "CASCADE":
            print("Cascade CMS rejected the request:", failure.message)
        elif failure.category == "NETWORK":
            print("Network error occurred:", failure.message)
        elif failure.category == "LIBRARY":
            print("Library or parsing error:", failure.message)
        elif failure.category == "CALLBACK":
            print("User callback exception:", failure.message)
```

Disabling `exit_on_failure` keeps long-lived processes or server wrappers alive when individual chains encounter errors, categorized as `CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK`.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting batch asset migration script.")
with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)
script_log.log_note("Batch execution completed.")
```

The `script_log` helper can be imported and called directly from anywhere in your custom scripts to inject notes into the library's log stream.

<!-- synthesized-for: 3.10.2 -->
