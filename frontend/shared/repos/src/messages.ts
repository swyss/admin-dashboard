/** Labels of the repository bar; modules merge them as `<module>.repo`. */
const de = {
  local: 'Nur lokal',
  synced: 'Synchronisiert',
  ahead: 'Nicht übertragene Änderungen',
  behind: 'Remote ist neuer',
  conflict: 'Konflikt',
  error: 'Synchronisationsfehler',
  unavailable: 'Nicht verfügbar',
  sync: 'Synchronisieren',
  resolve: 'Remote übernehmen',
  lastSync: 'Letzte Synchronisation',
  never: 'nie',
  files: 'Dateien',
  localHint: 'Kein Remote-Repository konfiguriert. Änderungen werden lokal versioniert.',
  conflictHint:
    'Die lokalen Commits bleiben erhalten. Konflikt im Repository lösen oder den Remote-Stand übernehmen (lokale Commits landen auf einem Backup-Branch).',
  resolveConfirm: 'Remote-Stand übernehmen? Die lokalen Commits werden auf dem Branch {branch} gesichert.',
  resolved: 'Remote übernommen. Lokale Commits gesichert auf {branch}.',
  cancel: 'Abbrechen',
}

const en: typeof de = {
  local: 'Local only',
  synced: 'Synchronized',
  ahead: 'Changes not pushed',
  behind: 'Remote is newer',
  conflict: 'Conflict',
  error: 'Sync error',
  unavailable: 'Unavailable',
  sync: 'Sync',
  resolve: 'Use remote',
  lastSync: 'Last sync',
  never: 'never',
  files: 'files',
  localHint: 'No remote repository configured. Changes are versioned locally.',
  conflictHint: 'Local commits are kept. Resolve the conflict in the repository or use the remote state (local commits go to a backup branch).',
  resolveConfirm: 'Use the remote state? Local commits are saved on branch {branch}.',
  resolved: 'Remote state adopted. Local commits saved on {branch}.',
  cancel: 'Cancel',
}

export const repoMessages = { de, en }
