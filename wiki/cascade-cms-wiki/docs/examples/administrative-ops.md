# Administrative Operations: Messages & Preferences

These administrative operations allow you to manage the signed-in user's inbox messages and account preferences instead of CMS assets. They follow the exact same session, operations builder, and submit flow covered in [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.cmstypes import Message
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    
    messages = results.success[0].elements
    if messages:
        target_message = messages[0]

with Cascade(environment_variables) as cascade:
    cascade.operations.markMessage(target_message)
    cascade.operations.deleteMessage(target_message)
    results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps take a `Message` object as their input and return a `CascadeSuccess` response indicating whether the operation succeeded.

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
    cascade.operations.editPreference(preference(name="theme", value="dark"))
    results = cascade.submit_requests()
```

Reading preferences returns a payload container of current user preferences, and `editPreference` updates a single user preference at a time using the `preference` payload type.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
