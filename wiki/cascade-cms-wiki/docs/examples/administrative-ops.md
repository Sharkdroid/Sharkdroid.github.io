# Administrative Operations: Messages & Preferences

These operations manage the signed-in user's inbox and preferences rather than CMS assets, and follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Message

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    messages = [elem for elem in results.success[0].elements if isinstance(elem, Message)]

if messages:
    msg_to_mark = messages[0]
    msg_to_mark.marked = "read"

    msg_to_delete = messages[1] if len(messages) > 1 else messages[0]

    with Cascade(environment_variables) as cascade:
        cascade.operations.markMessage(msg_to_mark)
        cascade.operations.deleteMessage(msg_to_delete)
        results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps accept a `Message` object as input and return a `CascadeSuccess` response indicating whether the operation succeeded.

---

## Preferences: read, edit

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import preference

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    results = cascade.submit_requests()

    pref = preference(name="my-preference", value="new-value")
    cascade.operations.editPreference(pref)
    edit_results = cascade.submit_requests()
```

The `readPreferences` operation returns a `SimplePayload` containing the user preferences. Preferences are updated individually via the `editPreference` operation using a `preference` payload, rather than in bulk.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
