# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop's main thread via `OperationChain.execute()` or `OperationChain.execute_async()`. Executing heavy computations directly in them blocks the event loop and slows down the entire concurrent batch of requests. Passing a `ProcessPoolExecutor` moves that CPU-heavy work out to worker processes so the event loop remains free to await network I/O.

---

## When to Use `ProcessPoolExecutor`

* Resizing, compressing, or watermarking large binary images attached to assets.
* Parsing, validating, or transforming giant XML/JSON payload trees.
* Running intensive regular expression scans and replacements over large HTML body strings.
* Cryptographic hashing or digital signing of large document buffers.
* Light metadata adjustments or simple field updates do not need it and should stay on standard synchronous or async callbacks.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

# Module-level CPU-bound callback function (required for pickling)
def optimize_image(asset: Asset) -> Asset:
    # Perform heavy processing here
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    # Create a ProcessPoolExecutor using available CPU cores
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(id).then(optimize_image)
        # Pass the executor to submit_requests for CPU-bound callback work
        results = cascade.submit_requests(executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Raises a pickling error at runtime: lambda functions cannot be pickled
cascade.operations.read(identifier).then(lambda asset: asset)

# ✓ Correct: module-level function can be pickled by multiprocessing
def my_callback(asset: Asset) -> Asset:
    return asset

cascade.operations.read(identifier).then(my_callback)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool gives true parallelism and separate memory spaces, but requires picklable callbacks and incurs inter-process communication overhead. The thread pool shares memory and requires no pickling, but Python's Global Interpreter Lock (GIL) prevents CPU-bound code from running in parallel. Use `ThreadPoolExecutor` (which the library uses by default when none is given) for I/O-bound tasks, and `ProcessPoolExecutor` exclusively for CPU-bound work.

---

## Performance Considerations

Process startup and IPC serialization overhead can outweigh the parallelization benefit for very fast, lightweight callbacks. Additionally, network and HTTP concurrency is capped by the driver's request limit (`MAX_REQUESTS = 50`) whichever executor you use.

<!-- synthesized-for: 3.10.2 -->
