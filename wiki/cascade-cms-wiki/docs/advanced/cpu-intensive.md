# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop, which can block concurrent operations when processing heavy data. CPU-heavy work in these callbacks slows down the entire batch by starving the event loop of cycles. Passing a process pool moves that heavy work out to separate worker processes, keeping the event loop free to handle network requests concurrently.

---

## When to Use `ProcessPoolExecutor`

* Resizing, compressing, or watermarking large binary image payloads.
* Parsing massive XML or JSON trees read from the CMS.
* Running heavy regular expression matching or parsing over large HTML body content.
* Transforming or reformatting deeply nested asset structures.
* **Avoid for:** Light metadata updates, simple dictionary manipulation, or purely I/O-bound tasks where a default thread pool or standard execution is more than enough.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.wrapper import Cascade

# CPU-bound callback must be defined at module level for pickling
def optimize_image(asset):
    # Heavy image processing logic goes here
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    # Create a process pool using available CPU cores
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(id).then(optimize_image)
        # Pass the executor to submit_requests for CPU-bound work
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
cascade.operations.read(id).then(lambda asset: heavy_transform(asset))

# ✓ Correct module-level function:
def my_callback(asset):
    return heavy_transform(asset)

cascade.operations.read(id).then(my_callback)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool gives true parallelism and separate memory spaces, but requires picklable callbacks and carries an overhead cost per task for serialization. The thread pool shares memory and requires no pickling, making it much cheaper for quick tasks, but the Global Interpreter Lock (GIL) prevents CPU-bound Python code from running in true parallel across threads. Use `ThreadPoolExecutor` (which is the default when running I/O-bound tasks) for I/O operations, and `ProcessPoolExecutor(max_workers=<cpu_count>)` exclusively for heavy CPU-bound processing.

---

## Performance Considerations

Worker process initialization and inter-process communication overhead can outweigh the performance benefit when executing very fast or lightweight callbacks. Additionally, network and HTTP concurrency is fundamentally bounded by the driver's maximum request limit (`MAX_REQUESTS = 50`), regardless of how many worker processes or threads you allocate to your callback execution.

<!-- synthesized-for: 3.10.2 -->
