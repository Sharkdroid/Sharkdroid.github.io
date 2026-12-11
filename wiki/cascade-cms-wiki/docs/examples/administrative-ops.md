# Administrative Operations: Messages & Preferences

These operations manage the signed-in user's inbox and preferences rather than CMS assets, and follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    message = results.success[0].elements[0]

with Cascade(environment_variables) as cascade:
    cascade.operations.markMessage(message)
    cascade.operations.deleteMessage(message)
    results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps take a `Message` object as input and return `CascadeSuccess` via `parse_success`.

---

## Preferences: read, edit

```python
from cascade_cms.cmstypes import preference
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    cascade.operations.editPreference(preference(name="example_pref", value="new_value"))
    results = cascade.submit_requests()
```

Reading preferences returns a payload container parsed via `parse_payloads`, and preferences are updated individually through `editPreference` using single `preference` payload items.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
