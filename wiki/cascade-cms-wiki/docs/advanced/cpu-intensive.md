# CPU-Intensive Tasks

Synchronous callbacks run by default on the library's event loop via `execute_async()`. Heavy synchronous work placed there can block the event loop and slow down the entire concurrent batch. A `ProcessPoolExecutor` moves CPU-heavy tasks out to worker processes so they execute in true parallel.

---

## When to Use `ProcessPoolExecutor`

- Heavy image processing, resizing, or transformation tasks
- Parsing, validating, or serializing very large files or payloads
- Complex regular expression matching or text manipulation over massive HTML bodies or data sets
- Light callbacks that only mutate simple fields do not need a process pool and run efficiently on the default thread pool or event loop.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset, IdentifierType
from cascade_cms.wrapper import Cascade

def optimize_image(asset):
    # CPU-heavy transformation running in a worker process
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="file")
    
    # Attach the module-level CPU-bound callback to the chain
    cascade.operations.read(identifier).then(optimize_image)
    
    # Hand the ProcessPoolExecutor to submit_requests
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        results = cascade.submit_requests(executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Raises a pickling error at runtime: lambda cannot be pickled
cascade.operations.read(identifier).then(lambda asset: asset)

# ✓ Correct: defined at module level and fully picklable
def process_asset(asset):
    return asset

cascade.operations.read(identifier).then(process_asset)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool provides true parallelism across multiple CPU cores and runs in separate memory spaces, but requires picklable functions and incurs higher serialization overhead per task. The thread pool shares the same memory space, requires no function pickling, and has lower overhead, but Python's Global Interpreter Lock (GIL) prevents CPU-bound Python bytecode from running in parallel. The library defaults to using a `ThreadPoolExecutor` for I/O-bound work when no executor is explicitly supplied. Use `ProcessPoolExecutor` for CPU-heavy transformations and `ThreadPoolExecutor` (or the default executor) for standard I/O-bound operations.

---

## Performance Considerations

The process startup cost and inter-process communication overhead can sometimes outweigh the performance benefit for very fast or lightweight callbacks. Additionally, network and HTTP request concurrency against Cascade CMS is capped by the driver's request limit of 50 concurrent requests (`MAX_REQUESTS = 50`) regardless of which executor you choose.

<!-- synthesized-for: 3.10.2 -->
