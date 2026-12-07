# Administrative Operations: Messages & Preferences

These administrative operations manage the signed-in user's inbox and account preferences rather than CMS assets. They follow the same session, operations, and submit flow established in [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.wrapper import Cascade
from cascade_cms.cmstypes import Message

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    list_results = cascade.submit_requests()
    
    # Pick a message from the results and perform administrative updates
    for inbox in list_results.success:
        for msg in inbox.elements:
            cascade.operations.markMessage(msg)
            cascade.operations.deleteMessage(msg)
            
    action_results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` operations take a `Message` object as input and return `CascadeSuccess` upon completion.

---

## Preferences: read, edit

```python
from cascade_cms.wrapper import Cascade
from cascade_cms.cmstypes import preference

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    pref_results = cascade.submit_requests()
    
    # Update a user preference using the preference payload
    pref_payload = preference(name="theme", value="dark")
    cascade.operations.editPreference(pref_payload)
    edit_results = cascade.submit_requests()
```

Reading preferences returns a `SimplePayload` container of user settings. Preferences are updated individually via `editPreference` using a `preference` payload rather than in bulk.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
