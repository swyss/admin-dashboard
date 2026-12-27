# Developer Guide: Internationalization (i18n)

**English version** | [Deutsch](04-entwicklung.md)

This guide explains how the project uses internationalization and how to maintain bilingual support.

## Overview

The Modular Admin project uses different i18n approaches for different components:

| Component | i18n Framework | Languages | Status |
|-----------|---|-----------|--------|
| **Frontend** | Vue-i18n | EN/DE | ✅ Production |
| **CLI** | Custom messages.py | EN/DE | ✅ Production |
| **Backend API** | None (English only) | EN | ✅ Design |
| **Documentation** | Separate files | EN/DE | 🔄 In progress |

## Frontend i18n (Vue-i18n)

### Location

```
frontend/app/src/
├── plugins/i18n.ts              ← i18n setup and initialization
├── locales/
│   ├── de.ts                    ← German translations
│   └── en.ts                    ← English translations
└── [components]                 ← Use $t() in templates

frontend/modules/m{XX}/src/
└── locales.ts                   ← Per-module translations (15 modules)
```

### Adding New UI Strings

1. **Add English translation** in `frontend/app/src/locales/en.ts`:

```typescript
app: {
  dashboard: {
    title: "Dashboard",
    subtitle: "Welcome to Modular Admin"
  }
}
```

2. **Add German translation** in `frontend/app/src/locales/de.ts`:

```typescript
app: {
  dashboard: {
    title: "Dashboard",
    subtitle: "Willkommen bei Modular Admin"
  }
}
```

3. **Use in Vue component**:

```vue
<template>
  <h1>{{ $t('app.dashboard.title') }}</h1>
  <p>{{ $t('app.dashboard.subtitle') }}</p>
</template>
```

### Type-Safe Translations

The i18n system includes TypeScript type checking:

```typescript
// Type-safe (compile error if key doesn't exist)
const title = $t('app.dashboard.title')

// Fallback if key missing
const text = $t('app.missing.key', 'Default text')
```

### Language Switching

Users can toggle language in the dashboard. The selection is saved to localStorage and persists across sessions.

```typescript
// Switch language programmatically
import { useI18n } from 'vue-i18n'

const { locale } = useI18n()
locale.value = 'en'  // or 'de'
```

---

## CLI i18n (messages.py)

### Location

```
cli/admin_cli/
├── messages.py                  ← Message keys and translations
├── menu.py                      ← CLI menu using i18n
├── orchestrator.py              ← Operations using i18n
├── checks.py                    ← Validation using i18n
└── [other files]                ← Any file with user-facing strings
```

### Adding New Messages

1. **Add MessageKey** to `cli/admin_cli/messages.py`:

```python
class MessageKey(StrEnum):
    MY_NEW_MESSAGE = "my_new_message"
    # ...
```

2. **Add English translation**:

```python
MESSAGES["en"] = {
    # ...
    MessageKey.MY_NEW_MESSAGE: "This is my new message",
}
```

3. **Add German translation**:

```python
MESSAGES["de"] = {
    # ...
    MessageKey.MY_NEW_MESSAGE: "Dies ist meine neue Nachricht",
}
```

4. **Use in Python code**:

```python
from admin_cli.messages import MessageKey, t

# Simple usage
print(t(MessageKey.MY_NEW_MESSAGE))

# In logging
self.log("info", t(MessageKey.SERVICES_STARTED))

# Store for later use
error_msg = t(MessageKey.CONFIG_ERROR)
```

### Initialize i18n

By default, CLI uses German ('de'). To initialize with English:

```python
from admin_cli.messages import init_i18n

# Set to English
init_i18n('en')

# Or German
init_i18n('de')
```

Auto-detect system locale (optional enhancement):

```python
import locale
system_locale = locale.getlocale()[0]
user_locale = 'en' if system_locale and 'en' in system_locale else 'de'
init_i18n(user_locale)
```

---

## Backend (No i18n)

### Design

The backend intentionally does **not** use i18n:

- **API responses** are always in English
- **Error messages** are consistent across all clients (web, mobile, CLI)
- **Error codes** (e.g., `RATE_LIMITED`, `UNAUTHORIZED`) are language-independent
- **Field names** in JSON responses are English

### Why?

1. **Consistency**: All clients see the same error messages
2. **Simplicity**: Backend doesn't need language switching logic
3. **Standard**: REST APIs typically use English
4. **Frontend handles UI**: Frontend translates backend errors if needed

### Example

Backend error response (always English):

```json
{
  "detail": "Authentication failed: invalid credentials",
  "code": "INVALID_CREDENTIALS"
}
```

Frontend translates for user (if desired):

```vue
<!-- Option 1: Show backend error directly -->
<p>{{ error.detail }}</p>

<!-- Option 2: Translate using i18n -->
<p v-if="error.code === 'INVALID_CREDENTIALS'">
  {{ $t('errors.invalid_credentials') }}
</p>
```

---

## Documentation (Bilingual Versions)

### Structure

```
docs/
├── 01-installation.md           ← German
├── 02-konfiguration.md          ← German
├── ...
├── 01-installation-en.md        ← English
├── 02-configuration-en.md       ← English
├── ...
└── README_EN.md                 ← English index
```

### Adding New Documentation

1. **Write in English first** (default development language):
   - `docs/XX-topic-en.md`

2. **Translate to German**:
   - `docs/XX-thema.md`

3. **Link between versions** at the top:
   ```markdown
   # Topic Title

   **English version** | [Deutsch](XX-thema.md)
   ```

### Translation Tools

For efficiency, consider using:
- **DeepL API** (high quality, paid)
- **Google Translate** (free, decent quality)
- **Manual translation** (best quality, time-intensive)

---

## Code Comments & Naming

### Standards

Starting now, all new code should follow:

| Aspect | Language | Example |
|--------|----------|---------|
| **Comments** | English | `# Initialize database connection` |
| **Docstrings** | English | `"""Connect to database."""` |
| **Variable names** | English | `connection_string`, `user_id` |
| **Function names** | English | `initialize_db()`, `get_user()` |
| **Class names** | English | `DatabaseManager`, `UserService` |
| **Commit messages** | English | `feat: add bilingual CLI support` |

### Technical Terms

Some terms remain in English even in German contexts:
- `Backend`, `Frontend`
- `API`, `REST`, `JSON`
- `Docker`, `Container`
- `Git`, `Repository`
- `Database`, `PostgreSQL`, `Redis`

---

## Testing i18n

### Frontend Tests

```typescript
import { createI18n } from 'vue-i18n'
import { mount } from '@vue/test-utils'

test('displays correct language', () => {
  const i18n = createI18n({ locale: 'en', messages: {...} })
  const wrapper = mount(MyComponent, { global: { plugins: [i18n] } })
  
  expect(wrapper.text()).toContain('English text')
})
```

### CLI Tests

```python
from admin_cli.messages import init_i18n, t, MessageKey

def test_english_messages():
    init_i18n('en')
    assert t(MessageKey.START_ALL_DEV) == "Start all · Development"

def test_german_messages():
    init_i18n('de')
    assert t(MessageKey.START_ALL_DEV) == "Alles starten · Entwicklung"
```

### Validation

Ensure all MessageKeys have translations:

```python
from admin_cli.messages import MessageKey, MESSAGES

def test_all_messages_translated():
    for key in MessageKey:
        for locale in ['en', 'de']:
            assert key.value in MESSAGES[locale], \
                f"Missing {locale} translation for {key}"
```

---

## Migration Checklist

When converting code to use i18n:

- [ ] Identify all hardcoded user-facing strings
- [ ] Add MessageKey to messages.py (or locales.ts)
- [ ] Add English translation
- [ ] Add German translation
- [ ] Replace hardcoded string with `t(MessageKey.XXX)` or `$t('key')`
- [ ] Test both languages
- [ ] Update documentation if behavior changed

---

## Best Practices

### ✅ DO

- Keep messages.py/locales.ts organized by category
- Use descriptive MessageKey names
- Keep translations consistent (use same term for same concept)
- Test both languages
- Write comments in English

### ❌ DON'T

- Hardcode user-facing strings in code
- Translate backend API responses
- Use different terminology for same concept in EN vs DE
- Forget to add both EN and DE translations when adding a message
- Change message keys after they're in use (track old keys)

---

## Future Enhancements

Potential improvements:

1. **CLI locale auto-detection** from system locale
2. **CLI --lang flag** for explicit language selection
3. **Language persistence** in CLI (config file)
4. **Backend error message translation** (optional frontend feature)
5. **Translation automation** (CI/CD integration)
6. **Missing translation warnings** in development mode

---

**See Also:**
- [Configuration Guide](02-configuration-en.md)
- [Frontend Docs](../frontend/)
- [Backend Docs](../backend/)
