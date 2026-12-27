# Project Consolidation & Internationalization Plan

**Goal**: Consolidate project to English as development language while maintaining bilingual dashboard (EN/DE).

## Phase 1: CLI Internationalization ✅ [In Progress]

### Status
- ✅ Created `cli/admin_cli/messages.py` with bilingual MessageKey enum and translation dictionary
- 🔄 Refactoring CLI Python files to use i18n:
  - `orchestrator.py` - Error messages, status displays
  - `menu.py` - Menu items, hints, all user-facing strings
  - `services.py` - Service labels and descriptions
  - `checks.py` - Validation messages
  - Other files in `cli/admin_cli/`

### Implementation Details
```python
# Usage pattern
from admin_cli.messages import MessageKey, t

# In code:
self.log("info", t(MessageKey.SERVICES_STARTED))
error_msg = t(MessageKey.CONFIG_ERROR)
```

### Files Modified
- [ ] `cli/admin_cli/orchestrator.py` - ~21 German strings
- [ ] `cli/admin_cli/menu.py` - Menu labels, hints
- [ ] `cli/admin_cli/services.py` - Service specs
- [ ] `cli/admin_cli/checks.py` - Validation messages
- [ ] `cli/admin_cli/output.py` - Display formatting

---

## Phase 2: Backend Standardization ✅ [Complete]

### Status
- ✅ Backend already uses English for all API responses
- ✅ Error codes/messages are consistent English
- ✅ No changes needed - intentional design for API consistency

### Notes
- FastAPI error responses remain English (standard practice)
- Error messages sent via REST API consistent across clients
- Internal backend code comments: English

---

## Phase 3: Frontend UI (Bilingual) ✅ [Complete]

### Status
- ✅ Vue-i18n fully configured and active
- ✅ All 15 modules have bilingual translations (DE/EN)
- ✅ Language toggle works in dashboard
- ✅ Locale storage in localStorage

### Files
- `frontend/app/src/plugins/i18n.ts` - i18n setup
- `frontend/app/src/locales/de.ts` - German UI strings
- `frontend/app/src/locales/en.ts` - English UI strings
- `frontend/modules/m{XX}/src/locales.ts` - Per-module translations (15 modules)
- `frontend/shared/repos/src/messages.ts` - Shared repo status messages

### Language Support
- ✅ Dashboard UI (EN/DE toggle)
- ✅ All component labels
- ✅ Error messages
- ✅ Notifications
- ✅ Help texts

---

## Phase 4: Documentation Translation 📝 [To Do]

### Create English Versions
- [ ] `docs/en/01-installation.md`
- [ ] `docs/en/02-configuration.md`
- [ ] `docs/en/03-operation.md`
- [ ] `docs/en/04-development.md`
- [ ] `docs/en/05-security.md`
- [ ] `docs/en/06-troubleshooting.md`
- [ ] `docs/en/07-dashboards.md`
- [ ] `docs/en/08-git-apps.md`
- [ ] `docs/en/09-settings.md`
- [ ] `docs/en/10-smarthome.md`
- [ ] `docs/en/11-calendar.md`

### Keep German Versions
- Keep `docs/{01-11}*.md` as German reference
- Update if discrepancies found with English

### Recommendation
- Use Python markdown-to-markdown translator
- Or use translation service (DeepL, etc.)
- Or manual translation (high quality)

---

## Phase 5: Configuration & Metadata

### Update Root Files
- [ ] `README.md` - English version + language-specific links
- [ ] `.env.example` - English comments
- [ ] `pyproject.toml` - Already English ✓
- [ ] `package.json` - Already English ✓
- [ ] Code comments - Audit for English-only
- [ ] Commit messages - Use English going forward

### Configuration Standards
```
Development Language: English
UI Language: Bilingual (English + German)
  - Dashboard: User can toggle
  - CLI: Respects system/configured locale
  - Backend API: English only
API Naming: English (camelCase in JSON)
Variables: English
Comments: English
Documentation: Bilingual (separate versions)
```

---

## Phase 6: Code Audit & Cleanup

### Identify Remaining German
- [ ] Grep for German characters/words in source code
- [ ] Variable names (should be English)
- [ ] Code comments (should be English)
- [ ] String constants outside i18n

### Standardize Naming
- [ ] Class/function/variable names: English
- [ ] Database columns: English
- [ ] API field names: English
- [ ] File/folder names: English

---

## Phase 7: Testing & Validation

### Manual Testing
- [ ] CLI menu in English ✓
- [ ] CLI menu in German ✓
- [ ] Dashboard language toggle works
- [ ] All module translations display correctly
- [ ] API errors consistent

### Automated Tests
- [ ] Check all MessageKey entries have EN/DE translations
- [ ] CLI unit tests pass with new i18n
- [ ] E2E tests: validate language switching

---

## Implementation Order

1. **NOW**: CLI refactoring (messages.py + Python files)
2. **NEXT**: Document English docs folder structure
3. **AFTER**: Translate documentation (or create stubs)
4. **FINAL**: Code audit for remaining German strings

---

## Example: Complete Bilingual Workflow

### CLI User in German
```bash
$ python admin.py
┌─────────────────────────────────┐
│   Modular Admin · v0.11.0       │
└─────────────────────────────────┘

[Status Display showing German labels]

Menü:
  1) Alles starten · Entwicklung
  2) Alles starten · Produktion
  3) Alles stoppen
  ...
  q) Menü schliessen

Wahl eingeben: 1
Starte Container: postgresql, redis, ...
```

### CLI User in English
```bash
$ LANG=en_US.UTF-8 python admin.py
┌─────────────────────────────────┐
│   Modular Admin · v0.11.0       │
└─────────────────────────────────┘

[Status Display showing English labels]

Menu:
  1) Start all · Development
  2) Start all · Production
  3) Stop all
  ...
  q) Close menu (q)

Enter choice: 1
Starting containers: postgresql, redis, ...
```

### Dashboard User Toggle
```
🌐 Language: [Deutsch ▼]
  → Switch to English

[All UI updates to English]

🌐 Language: [English ▼]
  → Switch to Deutsch
```

---

## Notes

- **Frontend i18n**: Mature, production-ready (Vue-i18n)
- **CLI i18n**: New system (messages.py), being implemented
- **Backend**: Already English, no changes needed
- **Documentation**: Bilingual structure TBD
- **Git/Development**: Switch to English for new commits/comments

---

## Success Criteria

- ✅ CLI supports bilingual output (EN/DE)
- ✅ All UI strings use message keys (no hardcoded text)
- ✅ Dashboard toggles language correctly
- ✅ Documentation available in English
- ✅ All new development uses English
- ✅ Code comments in English
- ✅ Variable/function names in English
