# CPU-Intensive Tasks

By default, synchronous callbacks run on the event loop. Running CPU-heavy work there blocks the event loop and slows down the whole concurrent batch, so passing a process pool moves that heavy work to separate worker processes.

---

## When to Use `ProcessPoolExecutor`

* Resizing or transcoding binary image assets
* Parsing or serializing massive XML, JSON, or text payloads
* Running heavy regular expressions or string transformations over large HTML bodies
* Lightweight formatting or logging callbacks that do not touch the CPU and should stay on the default executor

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

def optimize_image(asset: Asset) -> Asset:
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
# ✗ Fails at runtime with a pickling error:
cascade.operations.read(id).then(lambda asset: asset)

# ✓ Correct module-level function:
cascade.operations.read(id).then(optimize_image)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

A `ProcessPoolExecutor` provides true parallelism across multiple CPU cores using separate memory spaces, but it requires all callback functions to be picklable and introduces process-spawn overhead per task. A `ThreadPoolExecutor` shares memory and needs no pickling, making it cheaper and ideal for I/O-bound work, but the Global Interpreter Lock (GIL) prevents CPU-bound tasks from running in parallel. The library defaults to using a `ThreadPoolExecutor` for I/O-bound operations when no executor is specified.

---

## Performance Considerations

The process start-up overhead can easily outweigh any performance benefit for very fast callbacks, making them slower than running inline. Additionally, overall HTTP concurrency is bounded by the driver's request limit of `MAX_REQUESTS = 50` regardless of how many worker processes or threads you configure.

<!-- synthesized-for: 3.10.2 -->
