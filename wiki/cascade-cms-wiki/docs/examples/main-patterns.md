# Main Patterns

These are common recipes for everyday asset workflows using version 3.10.2 of the `cascade_cms` library, assuming the shared setup below: imports, the environment dictionary, and sample identifiers built with `IdentifierType` and `Path`.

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
old_page = Path(path="/old-page", asset_type="page")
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

A read operation retrieves a dynamic wrapper around the raw Cascade asset JSON payload. Passing `Asset` to `submit_requests()` ensures the results are typed correctly.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(page_a)
    results = cascade.submit_requests()

for failure in results.failed:
    print(f"Failed on step {failure.step_name}: {failure.message}")
```

The edit step saves modified assets back to Cascade. If any chain fails, inspect `results.failed` to examine the category and message of the failure.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(page_a).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You can pass an optional `publishInformation` payload to control unpublish settings, or call `publish()` directly on an identifier when no preceding edit is needed.

---

## Search

```python
search_payload = SearchInformation(
    siteName="default",
    searchTerms="news",
    searchFields=["name", "title"],
    searchTypes=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for match in results.success:
    for element in match.elements:
        print(element)
```

Search operations use `SearchInformation` payloads imported from `cascade_cms.cmstypes` and return `ListElements` containers containing matching identifiers or objects.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(identifiers).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
for failure in results.failed:
    print(f"Chain {failure.chain_index} failed with: {failure.message}")
```

Passing a sequence of identifiers to an operation fans the call out into independent chains (Approach A), executing them concurrently while tracking individual successes and failures.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)

for failure in results.failed:
    if failure.category.value == "CASCADE":
        print(f"API rejected request: {failure.message}")
    elif failure.category.value == "NETWORK":
        print(f"Network error: {failure.message}")
    elif failure.category.value == "LIBRARY":
        print(f"Library error: {failure.message}")
    elif failure.category.value == "CALLBACK":
        print(f"Callback exception: {failure.message}")
```

Passing `exit_on_failure=False` to `Cascade` keeps long-lived processes like MCP servers alive when errors occur, allowing you to categorize failures into `CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK`.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting automated batch update")
    cascade.operations.read(page_a).publish(page_a)
    results = cascade.submit_requests()
    script_log.log_note("Finished automated batch update")
```

The `script_log` helper can be imported and called anywhere within your script to record custom notes directly to the library's log stream.

<!-- synthesized-for: 3.10.2 -->
