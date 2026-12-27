# Developer Quick Reference: i18n & Consolidation

**TL;DR - English is the development language. Use i18n for user-facing strings.**

---

## 🎯 Key Rules

1. **Code**: English only (variables, functions, comments, commits)
2. **UI Strings**: Use i18n (never hardcode user-facing text)
3. **API**: English responses (backend intentional design)
4. **Documentation**: English first, then translate to German

---

## 🎭 Frontend (Vue 3)

### Add a New UI String

**File**: `frontend/app/src/locales/en.ts`
```typescript
export const en = {
  dashboard: {
    welcomeMessage: "Welcome to Modular Admin"
  }
}
```

**File**: `frontend/app/src/locales/de.ts`
```typescript
export const de = {
  dashboard: {
    welcomeMessage: "Willkommen bei Modular Admin"
  }
}
```

**Use in component**:
```vue
<template>
  <h1>{{ $t('dashboard.welcomeMessage') }}</h1>
</template>
```

**Get current language**:
```vue
<script setup>
import { useI18n } from 'vue-i18n'
const { locale } = useI18n()
console.log(locale.value)  // 'en' or 'de'
</script>
```

---

## 🖥️ Backend/CLI (Python)

### Add a New Message

**File**: `cli/admin_cli/messages.py`

Step 1: Add MessageKey
```python
class MessageKey(StrEnum):
    WELCOME_MESSAGE = "welcome_message"
```

Step 2: Add English translation
```python
MESSAGES["en"] = {
    MessageKey.WELCOME_MESSAGE: "Welcome to Modular Admin",
}
```

Step 3: Add German translation
```python
MESSAGES["de"] = {
    MessageKey.WELCOME_MESSAGE: "Willkommen bei Modular Admin",
}
```

**Use in code**:
```python
from admin_cli.messages import MessageKey, t, init_i18n

init_i18n('en')  # Set to English (default is 'de')
print(t(MessageKey.WELCOME_MESSAGE))  # "Welcome to Modular Admin"
```

---

## 📖 Documentation

### Add English Documentation

1. Create file: `docs/XX-topic-en.md`
2. Write in English
3. Add header with language selector:
```markdown
# Topic Title

**English version** | [Deutsch](XX-thema.md)
```

4. Create German version: `docs/XX-thema.md`
5. Add header with reverse link:
```markdown
# Thema Titel

**English version** | [Deutsch](XX-topic-en.md)
```

---

## ✅ Code Review Checklist

```
[ ] No hardcoded German strings in Python
[ ] No hardcoded strings in Vue templates  
[ ] All user-facing text uses i18n
[ ] Both EN and DE translations exist
[ ] Code comments in English
[ ] Variable/function names in English
[ ] Commit message in English
[ ] No trailing whitespace
[ ] Tests pass
```

---

## 🔍 Find Hardcoded Strings

### In Python
```bash
# Find German strings (keywords)
grep -r "Dienste\|Starten\|Stoppen\|Fehler\|Warnung" cli/admin_cli/*.py
```

### In Vue
```bash
# Find hardcoded strings in templates
grep -r "{{ ['\"]" frontend/app/src/
```

---

## 🌐 Language Codes

| Code | Language | Usage |
|------|----------|-------|
| `en` | English | Used in code, frontend, backend |
| `de` | Deutsch | German translation |

---

## 📚 More Information

| Topic | File |
|-------|------|
| **Complete i18n Reference** | [docs/I18N_REFERENCE.md](docs/I18N_REFERENCE.md) |
| **Development Guide** | [docs/04-development-en.md](docs/04-development-en.md) |
| **Consolidation Plan** | [CONSOLIDATION_PLAN.md](CONSOLIDATION_PLAN.md) |
| **CLI Messages** | [cli/admin_cli/messages.py](cli/admin_cli/messages.py) |
| **Frontend i18n Setup** | [frontend/app/src/plugins/i18n.ts](frontend/app/src/plugins/i18n.ts) |

---

## ⚡ Common Tasks

### "I added a string, now I need to translate it"

1. Add to `messages.py` / `locales/en.ts`
2. Add to `messages.py` / `locales/de.ts`
3. Use `t(MessageKey.XXX)` or `$t('key')`

### "How do I test both languages?"

**Frontend**: Click language toggle in dashboard
**CLI**: `init_i18n('en')` / `init_i18n('de')`

### "My commit message was in German"

No problem for existing code, but new commits should use English.

---

## 🚀 Examples

### Example 1: Backend Error Message

**Before**:
```python
raise OperationError("Datenbank-Container nicht erreichbar")
```

**After**:
```python
from admin_cli.messages import MessageKey, t
raise OperationError(t(MessageKey.DB_CONTAINER_UNREACHABLE))
```

### Example 2: Menu Item

**Before**:
```python
Item("1", "Alles starten · Entwicklung", ...)
```

**After**:
```python
from admin_cli.messages import MessageKey, t
Item("1", t(MessageKey.START_ALL_DEV), ...)
```

### Example 3: Vue Component

**Before**:
```vue
<p>Willkommen</p>
```

**After**:
```vue
<p>{{ $t('app.welcome') }}</p>
```

---

## ❓ FAQ

**Q: Do I need to know German?**  
A: No, just English for development. Translations are handled separately.

**Q: Can I add other languages?**  
A: Yes! Add to MessageKey and MESSAGES dict. Same pattern for other locales.

**Q: What if I hardcode a string by mistake?**  
A: Create MessageKey, add translations, refactor in separate commit.

**Q: Does i18n slow down the app?**  
A: No, it's just dictionary lookups at startup.

**Q: How do users change language in CLI?**  
A: System locale auto-detection (planned feature) or `--lang` flag.

---

## 🐛 Troubleshooting

**Problem**: `ModuleNotFoundError: No module named 'admin_cli.messages'`  
**Solution**: Make sure you're in project root and messages.py exists

**Problem**: `KeyError: 'missing_key'` in frontend  
**Solution**: Add key to both `en.ts` and `de.ts`

**Problem**: Message shows up in English only  
**Solution**: Add German translation to `MESSAGES["de"]` or `de.ts`

---

**Version**: 1.0 | **Last Updated**: 2026-12-27
