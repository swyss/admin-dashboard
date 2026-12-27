// -----------------------------------------------------------------------------
// Module registry. New modules are added by `python admin.py module new <name>`, which
// also adds the workspace dependency. Keep the marker comments intact.
// -----------------------------------------------------------------------------
import { validateModules } from '@app/core'
import dashboard from '@app/module-dashboard'
import showcase from '@app/module-showcase'
import home from '@app/module-home'
import weather from '@app/module-weather'
import network from '@app/module-network'
import system from '@app/module-system'
import relationship from '@app/module-relationship'
import automation from '@app/module-automation'
import notes from '@app/module-notes'
import tasks from '@app/module-tasks'
import ledger from '@app/module-ledger'
import process from '@app/module-process'
import settings from '@app/module-settings'
import smarthome from '@app/module-smarthome'
import calendar from '@app/module-calendar'
// @module-imports

export const modules = validateModules([
  dashboard,
  showcase,
  home,
  weather,
  network,
  system,
  relationship,
  automation,
  notes,
  tasks,
  ledger,
  process,
  settings,
  smarthome,
  calendar,
  // @module-list
])
