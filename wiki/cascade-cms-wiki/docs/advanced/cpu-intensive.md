# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop via `OperationChain.execute()`, `OperationChain.execute_async()`, or `Cascade.submit_requests()`. Because CPU-heavy work executed directly on the event loop blocks it and slows the entire batch of concurrent requests, a `ProcessPoolExecutor` moves that heavy work to separate worker processes.

---

## When to Use `ProcessPoolExecutor`

* Image resizing, manipulation, or heavy format conversion over binary asset attachments
* Parsing, sanitizing, or transforming very large XML/HTML payloads or unstructured files
* Running complex regular expressions or deep structural analysis over massive text bodies
* Cryptographic hashing or security verification of large data sets
* Light callbacks (such as quick property updates or logging) do not need a process pool and should stay on the default thread pool executor or main event loop.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

# Module-level CPU-bound callback function
def optimize_image(asset: Asset) -> Asset:
    # Perform heavy image processing on the asset here
    return asset

with Cascade(environment_variables) as cascade:
    # Create a process pool using available CPU cores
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
# ✗ Incorrect: Lambda functions cannot be pickled and will raise an error at runtime
cascade.operations.read(identifier).then(lambda asset: asset)

# ✓ Correct: Module-level functions are picklable and work correctly in worker processes
def process_asset(asset: Asset) -> Asset:
    return asset

cascade.operations.read(identifier).then(process_asset)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool gives true parallelism and separate memory spaces, but requires picklable callbacks and carries a higher overhead per task. In contrast, the thread pool shares memory, requires no pickling, and has lower overhead, but Python's Global Interpreter Lock (GIL) prevents CPU-bound work from running in parallel. Use `ThreadPoolExecutor` (which is the default when `executor` is omitted for I/O-bound work) for network and I/O tasks, and `ProcessPoolExecutor` specifically for CPU-bound transformations.

---

## Performance Considerations

The process start-up cost and inter-process pickling overhead can easily outweigh the benefits for fast, lightweight callbacks. Additionally, HTTP concurrency is always bound by the driver's request limit of `MAX_REQUESTS = 50` regardless of which executor you choose.

<!-- synthesized-for: 3.10.2 -->
