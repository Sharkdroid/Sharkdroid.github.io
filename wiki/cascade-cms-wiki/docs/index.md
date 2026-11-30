# Cascade CMS REST Client

`cascade-cms-rest` is a typed, async Python client for the
[Hannon Hill Cascade CMS](https://www.hannonhill.com/products/cascade-cms/) REST API.
You describe the work as chains of operations (read, edit, publish and so on),
submit them as one batch, and get results back as values instead of exceptions.

```bash
pip install cascade-cms-rest
```

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset, IdentifierType

env = {
    "SERVER": "my-site",  # a label for logs, not a hostname
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://your-cascade-instance.com",
}
page = IdentifierType(id="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")

with Cascade(env) as cascade:
    cascade.operations.read(page)
    results = cascade.submit_requests(Asset)

for asset in results.success:
    print(asset.internal_type)
```

## Where to go next

- **[Getting Started](getting-started/index.md)**: your first script, operation chains and bulk operations.
- **[Core Concepts](core-concepts/index.md)**: the session, operations, chains, results and logging.
- **[Examples](examples/main-patterns.md)**: copyable recipes for reading, editing, publishing and searching.
- **[Advanced](advanced/index.md)**: debug logging and CPU-heavy callbacks.
- **[API Reference](operations/operations.md)**: every operation, type, and class, generated from the source.
- **[AI & Automation](ai/index.md)**: the MCP server and Claude Code skill built on this library.
