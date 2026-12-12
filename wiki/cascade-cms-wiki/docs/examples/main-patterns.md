# Main Patterns

These are common task-oriented recipes for the everyday asset workflow using version 3.10.2 of the library. Every recipe below assumes the following shared setup:

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset, IdentifierType, SearchInformation, publishInformation

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

page_a = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_b = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
old_page = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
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

A read operation retrieves the asset from Cascade, and passing `Asset` to `submit_requests()` returns a typed list of successful dynamic asset wrappers.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite)
    results = cascade.submit_requests()
    for failure in results.failed:
        print(failure.message)
```

The `edit` step uses the asset's own identifying metadata to build its per-request payload, writing back the transformed result from the previous read or callback step.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a)
    cascade.operations.publish(page_b, publishInformation(unpublish=True))
    results = cascade.submit_requests()
```

You pass a `publishInformation` payload when you need to configure options such as `unpublish`; otherwise, calling `publish()` on its own defaults to standard publishing behavior.

---

## Search

```python
with Cascade(environment_variables) as cascade:
    payload = SearchInformation(siteName="default", searchTerms="news", searchFields=["title"], searchTypes=["page"])
    cascade.operations.search(payload)
    results = cascade.submit_requests()
    for element in results.success[0].elements:
        print(element)
```

Search utilizes the `SearchInformation` payload and `parse_list_elements` parser, imported from `cascade_cms.cmstypes`, to yield elements matching the requested search criteria.

---

## Bulk operations

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_a, page_b]).edit(page_a, rewrite).publish([page_a, page_b])
    results = cascade.submit_requests()
    print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
    for failure in results.failed:
        print(failure.step_name, failure.message)
```

Passing a sequence of identifiers to operations like `read()` automatically fans out the work into independent chains, returning a `ChainResults` collection tracking successes and failures separately.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    for failure in results.failed:
        if failure.category == "CASCADE":
            print(f"API rejected request: {failure.message}")
        elif failure.category == "NETWORK":
            print(f"Network error: {failure.message}")
        elif failure.category == "LIBRARY":
            print(f"Library error: {failure.message}")
        elif failure.category == "CALLBACK":
            print(f"Callback error: {failure.message}")
```

Setting `exit_on_failure=False` on the `Cascade` context manager keeps long-lived processes or monitoring scripts alive when errors occur, allowing you to categorize failures into `CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK` values.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting batch synchronization job.")
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
script_log.log_note("Batch synchronization completed.")
```

The `script_log` helper can be called directly anywhere in your script to write custom notes and diagnostic entries into the library's active logfile.

<!-- synthesized-for: 3.10.2 -->
