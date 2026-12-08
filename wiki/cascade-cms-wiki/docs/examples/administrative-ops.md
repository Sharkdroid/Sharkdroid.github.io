# Administrative Operations: Messages & Preferences

These operations manage the signed-in user's inbox and preferences rather than CMS assets, and follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.wrapper import Cascade

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    messages = results.success[0]

with Cascade(environment_variables) as cascade:
    cascade.operations.markMessage(messages[0])
    cascade.operations.deleteMessage(messages[1])
    results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` methods accept a `Message` object as input, and both operations return `CascadeSuccess` when executed successfully.

---

## Preferences: read, edit

```python
from cascade_cms.cmstypes import preference
from cascade_cms.wrapper import Cascade

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    cascade.operations.editPreference(preference(name="theme", value="dark"))
    results = cascade.submit_requests()
```

The `readPreferences` operation returns a `SimplePayload` container of preferences, and preferences are edited individually by calling `editPreference` with a `preference` payload for each property update.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
