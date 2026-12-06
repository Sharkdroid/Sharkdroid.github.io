# Main Patterns

Here are common recipes for everyday asset workflows using version 3.10.2 of the `cascade_cms` library, assuming the shared setup block below:

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="folder")
page_a = Path(asset_type="page", path="/about", site_name="default")
page_b = Path(asset_type="page", path="/contact", site_name="default")
old_page = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")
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

A read operation retrieves a dynamic wrapper around the raw asset JSON payload. Passing `Asset` to `submit_requests()` validates and types the returned elements accordingly.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(rewrite)
    results = cascade.submit_requests()

    for failure in results.failed:
        print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

The `edit` step saves modified assets by addressing the request using the asset's own internal fields. Chaining `read`, a transformation callback, and `edit` allows you to fetch, modify, and persist updates within a single pipeline.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(rewrite).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You pass a `publishInformation` payload to a publish step when you need to configure options such as whether to unpublish; otherwise, calling `.publish()` directly defaults to standard publishing behavior.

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

    for list_element in results.success:
        for element in list_element.elements:
            print(element)
```

The search payload uses `SearchInformation` imported from `cascade_cms.cmstypes`, returning a `ListElements` container whose items can be iterated.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(rewrite).publish(identifiers)
    results = cascade.submit_requests()

    print(f"Success count: {len(results.success)}")
    print(f"Failure count: {len(results.failed)}")
    for failure in results.failed:
        print(f"Identifier {failure.identifier} failed: {failure.message}")
```

Passing a list of identifiers to operations like `read`, `edit`, or `publish` automatically fans out the request into independent, concurrent chains.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

    for failure in results.failed:
        if failure.category == "CASCADE":
            print(f"API rejected the request: {failure.message}")
        elif failure.category == "NETWORK":
            print(f"Network error occurred: {failure.message}")
        elif failure.category == "LIBRARY":
            print(f"Library-side error: {failure.message}")
        elif failure.category == "CALLBACK":
            print(f"User callback exception: {failure.message}")
```

Setting `exit_on_failure=False` prevents the context manager from raising on errors, keeping processes like long-running servers alive while categorizing failures into `CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK` types.

---

## Script logging

```python
with Cascade(environment_variables) as cascade:
    script_log.note("Starting custom batch update")
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    script_log.note("Batch update complete")
```

The `script_log` helper can be called directly from your script to log custom notes and diagnostic messages into the active execution logfile.

<!-- synthesized-for: 3.10.2 -->
