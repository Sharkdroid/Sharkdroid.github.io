# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop via `OperationChain.execute()`, `OperationChain.execute_async()`, or `Cascade.submit_requests()`. Placing CPU-heavy work directly in these callbacks blocks the event loop and slows down the entire batch of concurrent requests. Handing a `ProcessPoolExecutor` to the library offloads that work to separate worker processes.

---

## When to Use `ProcessPoolExecutor`

* Resizing, compressing, or transforming high-resolution images retrieved from assets.
* Parsing, validating, or indexing massive JSON, XML, or plain text files.
* Running heavy regular expressions or deep DOM manipulations over large HTML asset bodies.
* Light callbacks (such as quick property sets or simple transformations) that execute instantly and do not require offloading.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

def optimize_image(asset):
    # CPU-bound image optimization running in a worker process
    return asset

with Cascade(environment_variables) as cascade:
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(id).then(optimize_image)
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
cascade.operations.read(id).then(lambda a: a)

# ✓ Correct module-level function:
def my_callback(a):
    return a

cascade.operations.read(id).then(my_callback)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool provides true parallelism and separate memory spaces, but requires picklable callbacks and carries an inter-process communication overhead. The thread pool shares memory, requires no pickling, and has lower overhead, but the Global Interpreter Lock (GIL) prevents CPU-bound tasks from running in parallel. Use `ThreadPoolExecutor` for I/O-bound tasks and `ProcessPoolExecutor` for CPU-bound tasks.

---

## Performance Considerations

The worker process start-up and serialization cost can easily outweigh the benefit for fast, lightweight callbacks. Additionally, network and HTTP concurrency is fundamentally bounded by the driver's request limit of `MAX_REQUESTS = 50`, regardless of how many worker processes or threads are allocated to your executor.

<!-- synthesized-for: 3.10.2 -->
