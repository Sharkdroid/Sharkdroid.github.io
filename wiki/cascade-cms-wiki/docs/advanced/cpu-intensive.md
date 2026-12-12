# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop via `OperationChain.execute()`, `OperationChain.execute_async()`, or `Cascade.submit_requests()`. Because CPU-heavy work executed directly on the event loop blocks it and slows the entire concurrent batch, passing a process pool moves that work to separate worker processes.

---

## When to Use `ProcessPoolExecutor`

* Image resizing, manipulation, and optimization (e.g., optimizing high-resolution asset images before saving)
* Parsing, transforming, or validating very large XML, JSON, or text payloads
* Running heavy regular expressions or deep structural analysis over large HTML bodies
* Light callbacks such as simple field updates or status logging, which run quickly in-place and do not need a process pool

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset, IdentifierType
from cascade_cms.wrapper import Cascade

# Module-level callback function (required for pickling)
def rewrite(asset):
    asset.name = "updated"
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
    
    # Create a process pool using the available CPU count
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(identifier).then(rewrite)
        results = cascade.submit_requests(executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Raises a pickling error at runtime:
# cascade.operations.read(identifier).then(lambda asset: asset)

# ✓ Correct module-level function:
def my_callback(asset):
    return asset

cascade.operations.read(identifier).then(my_callback)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

A process pool provides true parallelism and separate memory spaces, but requires picklable callbacks and incurs serialization overhead per task. A thread pool shares memory and requires no pickling with very low overhead, but Python's Global Interpreter Lock (GIL) prevents CPU-bound tasks from executing in parallel. Use `ThreadPoolExecutor` (which `Cascade.submit_requests()` uses by default) for I/O-bound work, and `ProcessPoolExecutor` for CPU-bound work.

---

## Performance Considerations

The process start-up cost and inter-process pickling overhead can outweigh the parallelization benefit for fast, lightweight callbacks. Additionally, HTTP concurrency is bounded by the driver's request limit of 50 concurrent requests (`MAX_REQUESTS = 50`) regardless of which executor you choose.

<!-- synthesized-for: 3.10.2 -->
