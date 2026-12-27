# i18n Reference & Message Keys

**Complete reference for bilingual message system**

## Quick Start

### For Frontend Developers

```vue
<template>
  <!-- Use i18n in templates -->
  <h1>{{ $t('app.title') }}</h1>
  <button @click="switchLanguage">
    {{ $t('common.language') }}: {{ $i18n.locale.toUpperCase() }}
  </button>
</template>

<script setup>
import { useI18n } from 'vue-i18n'

const { t, locale } = useI18n()

function switchLanguage() {
  locale.value = locale.value === 'en' ? 'de' : 'en'
}
</script>
```

### For Backend/CLI Developers

```python
from admin_cli.messages import MessageKey, t, init_i18n

# Set language (default is 'de')
init_i18n('en')

# Use in code
print(t(MessageKey.START_ALL_DEV))
# Output: "Start all · Development"

# In logging
self.log("info", t(MessageKey.SERVICES_STARTED))
```

---

## Frontend Message Keys (Vue-i18n)

### Location
- `frontend/app/src/locales/de.ts` - German
- `frontend/app/src/locales/en.ts` - English
- `frontend/modules/m{XX}/src/locales.ts` - Per-module translations

### Message Structure

```typescript
// frontend/app/src/locales/en.ts
export const en = {
  common: {
    yes: "Yes",
    no: "No",
    cancel: "Cancel",
    save: "Save",
    delete: "Delete",
  },
  app: {
    title: "Modular Admin",
    dashboard: "Dashboard",
    settings: "Settings",
  },
  errors: {
    network: "Network connection error",
    notfound: "Page not found",
    unauthorized: "Unauthorized access",
  },
}
```

### Usage in Templates

```vue
<!-- Simple key -->
<p>{{ $t('common.yes') }}</p>

<!-- With parameters (if supported) -->
<p>{{ $t('errors.message', { name: 'User' }) }}</p>

<!-- Fallback if key doesn't exist -->
<p>{{ $t('missing.key', 'Default text') }}</p>
```

### Per-Module Messages

Each module has its own locales file:

```typescript
// frontend/modules/m05-system/src/locales.ts
export const locales = {
  en: {
    system: {
      title: "System",
      cpu: "Processor",
      memory: "Memory",
      disk: "Disk",
    }
  },
  de: {
    system: {
      title: "System",
      cpu: "Prozessor",
      memory: "Speicher",
      disk: "Datenträger",
    }
  }
}
```

---

## CLI Message Keys (messages.py)

### Location
- `cli/admin_cli/messages.py` - All keys and translations

### Available MessageKeys

#### Menu Items
```python
START_ALL_DEV              # "Start all · Development" / "Alles starten · Entwicklung"
START_ALL_PROD             # "Start all · Production" / "Alles starten · Produktion"
STOP_ALL                   # "Stop all" / "Alles stoppen"
STOP_ALL_NO_CONTAINERS     # "Stop app only" / "Nur App stoppen"
OPEN_APP                   # "Open app in browser" / "Anwendung im Browser öffnen"
LOGS                       # "View logs" / "Protokoll ansehen"
BACKUP                     # "Create backup" / "Sicherung erstellen"
RESTORE                    # "Restore from backup" / "Aus Sicherung wiederherstellen"
UPDATE                     # "Update system" / "System aktualisieren"
SETUP_ENV                  # "Setup configuration" / "Konfiguration einrichten"
TESTS                      # "Run tests" / "Tests ausführen"
BUILD                      # "Build frontend" / "Frontend erstellen"
CLOSE_MENU                 # "Close menu (q)" / "Menü schliessen (q)"
```

#### Status Messages
```python
RUNNING_SERVICES           # "Running services found" / "Laufende Dienste gefunden"
SERVICES_STARTED           # "Services started" / "Dienste gestartet"
SERVICES_STOPPED           # "Services stopped" / "Dienste gestoppt"
SERVICE_NOT_AVAILABLE      # "Service not available" / "Dienst nicht verfügbar"
DB_CONTAINER_UNREACHABLE   # "Database container unreachable" / "Datenbank-Container nicht erreichbar"
CONFIG_ERROR               # "Configuration error ..." / "Konfigurationsfehler ..."
CHECK_ENV                  # "check .env" / ".env prüfen"
DOCKER_REQUIRED            # "Docker daemon not running" / "Docker-Daemon läuft nicht"
PORT_IN_USE                # "Port already in use" / "Port wird bereits verwendet"
```

#### Hints/Descriptions
```python
HINT_START_DEV             # "Databases, Backend, Vite dev server" / "Datenbanken, Backend, Vite"
HINT_START_PROD            # "Build, Backend serves frontend" / "Build, Backend liefert aus"
HINT_STOP_ALL              # "Data is preserved" / "Daten bleiben erhalten"
HINT_STOP_NO_CONTAINERS    # "Databases keep running" / "Datenbanken laufen weiter"
HINT_OPEN_APP              # "Opens http://localhost:5173" / "Öffnet http://localhost:5173"
HINT_LOGS                  # "Live logs of selected service" / "Live-Protokoll des Dienstes"
HINT_BACKUP                # "Database and Git repository backup" / "Datenbank- und Git-Sicherung"
HINT_RESTORE               # "Restore from previous backup" / "Aus vorheriger Sicherung wiederherstellen"
HINT_UPDATE                # "Update project dependencies" / "Projekt-Abhängigkeiten aktualisieren"
HINT_SETUP_ENV             # "Create/regenerate .env file" / ".env-Datei erstellen/erneuern"
HINT_TESTS                 # "Run all test suites" / "Alle Test-Suites ausführen"
HINT_BUILD                 # "Frontend production build" / "Frontend-Produktionsbuild"
```

#### User Interactions
```python
ENTER_CHOICE               # "Enter choice" / "Wahl eingeben"
CONFIRM_ACTION             # "Confirm action" / "Aktion bestätigen"
PRESS_ENTER                # "Press Enter to continue..." / "Enter drücken zum Fortfahren..."
CLOSE_TO_SAVE              # "Close to save" / "Zum Speichern schliessen"
YES                        # "Yes" / "Ja"
NO                         # "No" / "Nein"
CANCELLED                  # "Cancelled" / "Abgebrochen"
```

#### Service Actions (Submenus)
```python
SERVICE_START              # "Start" / "Starten"
SERVICE_STOP               # "Stop" / "Stoppen"
SERVICE_RESTART            # "Restart" / "Neustarten"
SERVICE_LOGS               # "View logs" / "Protokoll ansehen"
SERVICE_OPEN               # "Open in browser" / "Im Browser öffnen"
BACK                       # "Back" / "Zurück"
```

### Usage Example

```python
from admin_cli.messages import MessageKey, t, init_i18n

# Initialize with English
init_i18n('en')

# Display menu item
label = t(MessageKey.START_ALL_DEV)
print(label)  # "Start all · Development"

# In logging
self.log("success", t(MessageKey.SERVICES_STARTED))

# Store for later
messages = {
    "start": t(MessageKey.START_ALL_DEV),
    "stop": t(MessageKey.STOP_ALL),
}
```

---

## Common Patterns

### Frontend: Conditional Translations

```vue
<template>
  <div v-if="error.code === 'TIMEOUT'">
    {{ $t('errors.timeout') }}
  </div>
  <div v-else-if="error.code === 'NETWORK'">
    {{ $t('errors.network') }}
  </div>
  <div v-else>
    {{ $t('errors.unknown') }}
  </div>
</template>
```

### Frontend: Dynamic Keys

```vue
<script setup>
const module = 'dashboard'
const key = 'title'
const message = $t(`${module}.${key}`)
</script>
```

### CLI: Error Messages

```python
def handle_error(exception):
    if isinstance(exception, ConfigError):
        return t(MessageKey.CONFIG_ERROR)
    elif isinstance(exception, DockerError):
        return t(MessageKey.DOCKER_REQUIRED)
    else:
        return str(exception)
```

### CLI: Formatted Output

```python
# Show status with translated labels
for service in services:
    status = t(MessageKey.SERVICES_STARTED) if service.is_up else t(MessageKey.SERVICES_STOPPED)
    print(f"{service.name}: {status}")
```

---

## Adding New Translations

### Step 1: Identify Hardcoded String

```python
# Before (hardcoded German)
print("Dienste gestartet")
```

### Step 2: Create Message Key

```python
class MessageKey(StrEnum):
    MY_SERVICES_STARTED = "my_services_started"
```

### Step 3: Add Translations

```python
MESSAGES["en"] = {
    MessageKey.MY_SERVICES_STARTED: "My services started",
}

MESSAGES["de"] = {
    MessageKey.MY_SERVICES_STARTED: "Meine Dienste gestartet",
}
```

### Step 4: Use Message Key

```python
# After (using i18n)
print(t(MessageKey.MY_SERVICES_STARTED))
```

---

## Language Codes

| Code | Language | Region |
|------|----------|--------|
| `en` | English | (all variants) |
| `de` | German | (all variants) |

Future expansion possible for other languages.

---

## Best Practices

### ✅ DO

- Create MessageKey for every user-facing string
- Keep messages concise and clear
- Use same terminology in EN and DE
- Group related messages in MESSAGES dict
- Test both languages during development
- Document new messages in this reference

### ❌ DON'T

- Hardcode user-facing strings
- Use different terms for same concept
- Forget to add both EN and DE translations
- Mix translation systems (use one per component)
- Store MessageKeys in databases (use translated value)

---

## Validation

### Check all keys have translations

```python
# In messages.py
def validate_messages():
    for key in MessageKey:
        for locale in ['en', 'de']:
            if key.value not in MESSAGES[locale]:
                print(f"Missing {locale} translation: {key}")

validate_messages()
```

### In CI/CD

Add to test suite:

```python
def test_message_coverage():
    """Ensure all message keys have translations."""
    for key in MessageKey:
        assert key.value in MESSAGES['en'], f"Missing EN: {key}"
        assert key.value in MESSAGES['de'], f"Missing DE: {key}"
```

---

## See Also

- [Frontend i18n Setup](../frontend/app/src/plugins/i18n.ts)
- [CLI Messages Module](../cli/admin_cli/messages.py)
- [Development Guide](04-development-en.md)
- [Vue-i18n Documentation](https://vue-i18n.intlify.dev/)
