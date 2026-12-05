# Administrative Operations: Messages & Preferences

These administrative operations manage the signed-in user's inbox and account preferences rather than CMS assets. They follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.wrapper import Cascade

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    
    messages = results.success[0].elements
    if messages:
        msg_to_mark = messages[0]
        msg_to_delete = messages[1] if len(messages) > 1 else messages[0]

with Cascade(environment_variables) as cascade:
    cascade.operations.markMessage(msg_to_mark)
    cascade.operations.deleteMessage(msg_to_delete)
    results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps take a `Message` object as input and return a `CascadeSuccess` response indicating whether the operation succeeded.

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

Reading preferences returns a container payload with the current user settings. Preferences are updated individually via the `editPreference` operation using a `preference` payload containing the single preference name and value.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
