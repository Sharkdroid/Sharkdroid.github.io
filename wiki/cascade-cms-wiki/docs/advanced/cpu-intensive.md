!!! danger "Documentation may be out of date"
    This page was not successfully updated in the latest synthesis run. If you notice inaccuracies, please open an issue.

<!-- synthesis-failed
- Potentially invented field names: ["'keywords' (near: ...e(asset: Asset) -> Asset:\n    asset.keywords = \n    return...)"]
-->

# CPU-Intensive Tasks

By default, synchronous callbacks run on the main event loop thread via `submit_requests()` or `execute_async()`. Because CPU-heavy work on the main thread blocks the event loop and slows down the entire batch of concurrent network requests, a process pool can be used to move that work to separate worker processes.

---

## When to Use `ProcessPoolExecutor`

- Heavy image processing and resizing operations on binary asset data.
- Parsing large files or structured documents retrieved from Cascade.
- Running complex, computationally expensive regular expressions over large HTML bodies.
- Light utility operations and simple field transformations that complete instantaneously and do not require process isolation.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset, IdentifierType
from cascade_cms.wrapper import Cascade

# Module-level CPU-bound callback function
def optimize_image(asset):
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="file")
    
    # Create a process pool utilizing all available CPU cores
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(identifier).then(optimize_image)
        results = cascade.submit_requests(Asset, executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Incorrect: Lambda functions cannot be pickled
cascade.operations.read(identifier).then(lambda asset: optimize_image(asset))

# ✓ Correct: Module-level functions are fully picklable
cascade.operations.read(identifier).then(optimize_image)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The `ProcessPoolExecutor` provides true parallelism across multiple CPU cores by utilizing separate memory spaces, but it requires all callbacks to be picklable and carries a serialization overhead per task. In contrast, a `ThreadPoolExecutor` shares memory, requires no pickling, and has lower overhead, but Python's Global Interpreter Lock (GIL) prevents CPU-bound tasks from executing in parallel. When no executor is specified, the library defaults to a thread pool for I/O-bound work. Use a thread pool for I/O-heavy operations (such as secondary network calls) and a process pool exclusively for CPU-bound data transformations.

---

## Performance Considerations

Worker process start-up and inter-process communication overhead can outweigh the performance benefit for very fast callbacks. Additionally, overall execution speed for network-bound tasks remains bounded by the driver's request limit (`MAX_REQUESTS = 50`), regardless of which executor is chosen.

<!-- synthesized-for: 3.10.2 -->
