import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import CategoryBreakdown from '../src/components/CategoryBreakdown.vue'
import CommitHistory from '../src/components/CommitHistory.vue'
import FileTree from '../src/components/FileTree.vue'
import LedgerTable from '../src/components/LedgerTable.vue'
import MarkdownEditor from '../src/components/MarkdownEditor.vue'
import MarkdownView from '../src/components/MarkdownView.vue'
import MonthSwitcher from '../src/components/MonthSwitcher.vue'
import RepoStatusCard from '../src/components/RepoStatusCard.vue'
import TagCloud from '../src/components/TagCloud.vue'
import TaskListEditor from '../src/components/TaskListEditor.vue'
import TextDiff from '../src/components/TextDiff.vue'
import { renderMarkdown } from '../src/utils/markdown'
import { diffLines, parseTaskInput, shiftMonth } from '../src/utils/text'

const global = { plugins: [createVuetify({ components })] }

describe('markdown rendering', () => {
  it('escapes raw HTML and blocks dangerous links', () => {
    const html = renderMarkdown('<script>alert(1)</script>\n\n[x](javascript:alert(1)) [y](https://example.org) <img src=x onerror=alert(1)>')
    expect(html).not.toContain('<script')
    expect(html).not.toContain('<img')
    expect(html).not.toContain('href="javascript')
    expect(html).toContain('href="https://example.org" target="_blank" rel="noopener noreferrer"')
  })

  it('renders task lists as disabled checkboxes', () => {
    const html = renderMarkdown('- [x] done\n- [ ] open')
    expect(html.match(/<input type="checkbox" disabled/g)).toHaveLength(2)
    expect(html).toContain('checked')
    expect(html).not.toContain('[x]')
  })

  it('shows an empty label', () => {
    expect(mount(MarkdownView, { props: { source: '  ', emptyLabel: 'Leer' } }).text()).toBe('Leer')
  })
})

describe('text helpers', () => {
  it('diffs lines', () => {
    const diff = diffLines('a\nb\nc', 'a\nB\nc\nd')
    expect(diff.map((l) => `${l.type[0]}${l.text}`)).toEqual(['sa', 'rb', 'aB', 'sc', 'ad'])
  })

  it('parses inline task syntax', () => {
    expect(parseTaskInput('Milch  kaufen !hoch @2026-12-24 #einkauf #coop')).toEqual({
      text: 'Milch kaufen',
      priority: 'high',
      due: '2026-12-24',
      tags: ['einkauf', 'coop'],
    })
    expect(parseTaskInput('nur Text').priority).toBeNull()
    expect(shiftMonth('2026-01', -1)).toBe('2025-12')
  })
})

describe('MarkdownEditor', () => {
  it('formats the selection and saves with Ctrl+S', async () => {
    const w = mount(MarkdownEditor, { props: { modelValue: 'Hallo Welt', mode: 'edit' } })
    const area = w.get('textarea').element as HTMLTextAreaElement
    area.setSelectionRange(6, 10)
    await w.get('[aria-label="Bold"]').trigger('click')
    expect(w.emitted('update:modelValue')![0]).toEqual(['Hallo **Welt**'])
    await w.get('textarea').trigger('keydown', { key: 's', ctrlKey: true })
    expect(w.emitted('save')).toHaveLength(1)
    await w.get('[data-testid="editor-mode-preview"]').trigger('click')
    expect(w.find('textarea').exists()).toBe(false)
  })

  it('is preview-only when read-only', () => {
    const w = mount(MarkdownEditor, { props: { modelValue: '# Titel', readonly: true } })
    expect(w.find('textarea').exists()).toBe(false)
    expect(w.find('h1').text()).toBe('Titel')
  })
})

describe('FileTree / TagCloud / CommitHistory / TextDiff', () => {
  it('groups files into folders and selects', async () => {
    const files = [
      { path: 'projekte/heizung.md', title: 'Heizung' },
      { path: 'willkommen.md', title: 'Willkommen', pinned: true },
      { path: 'projekte/sub/x.md' },
    ]
    const w = mount(FileTree, { props: { files, selected: 'willkommen.md' } })
    expect(w.get('[data-testid="folder-projekte"]').text()).toContain('2')
    await w.get('[data-testid="file-projekte/heizung.md"]').trigger('click')
    expect(w.emitted('select')).toEqual([['projekte/heizung.md']])
    await w.get('[data-testid="folder-projekte"]').trigger('click')
    expect(w.find('[data-testid="file-projekte/heizung.md"]').exists()).toBe(false)
  })

  it('toggles a tag filter', async () => {
    const w = mount(TagCloud, { props: { tags: { haus: 2, backen: 1 }, modelValue: 'haus' } })
    await w.get('[data-testid="tag-haus"]').trigger('click')
    expect(w.emitted('update:modelValue')).toEqual([[null]])
  })

  it('lists commits', async () => {
    const commits = [
      { sha: 'a'.repeat(40), author: 'Alex', date: '2026-12-20T10:00:00Z', message: 'zwei' },
      { sha: 'b'.repeat(40), author: 'Sam', date: '2026-12-19T10:00:00Z', message: 'eins' },
    ]
    const w = mount(CommitHistory, { props: { commits, selected: 'b'.repeat(40), locale: 'en' } })
    expect(w.get('[data-testid="commit-1"]').attributes('aria-pressed')).toBe('true')
    await w.get('[data-testid="commit-0"]').trigger('click')
    expect(w.emitted('select')).toEqual([['a'.repeat(40)]])
  })

  it('collapses unchanged lines', () => {
    const before = Array.from({ length: 20 }, (_, i) => `line ${i}`).join('\n')
    const after = before.replace('line 10', 'changed')
    const w = mount(TextDiff, { props: { before, after, context: 1 } })
    expect(w.get('[data-testid="diff-stats"]').text()).toContain('+1')
    expect(w.findAll('.diff__gap')).toHaveLength(2)
    expect(mount(TextDiff, { props: { before: 'x', after: 'x' } }).text()).toContain('No differences')
  })
})

describe('RepoStatusCard', () => {
  const status = {
    key: 'notes', title: 'Notizen', remote: 'https://github.com/me/notes.git', branch: 'main', head: 'abc1234',
    ahead: 2, behind: 0, state: 'conflict' as const, lastSyncAt: null, lastError: 'conflict', files: 4,
  }

  it('offers sync and conflict resolution', async () => {
    const w = mount(RepoStatusCard, { global, props: { status, canSync: true, canResolve: true } })
    expect(w.get('[data-testid="repo-state"]').text()).toBe('Conflict')
    expect(w.text()).toContain('↑2')
    await w.get('[data-testid="repo-sync-notes"]').trigger('click')
    expect(w.emitted('sync')).toHaveLength(1)
    expect(w.text()).toContain('Use remote')
  })

  it('explains local repositories', () => {
    const w = mount(RepoStatusCard, { global, props: { status: { ...status, remote: '', state: 'local', ahead: 0 }, canSync: true } })
    expect(w.find('[data-testid="repo-sync-notes"]').exists()).toBe(false)
    expect(w.text()).toContain('No remote configured')
  })
})

describe('TaskListEditor', () => {
  const items = [
    { id: 'a1', text: 'Milch', done: false, priority: 'high' as const, due: '2026-12-01', tags: ['laden'] },
    { id: 'b2', text: 'Brot', done: true },
  ]

  it('adds parsed tasks and marks overdue ones', async () => {
    const w = mount(TaskListEditor, { global, props: { items, editable: true, today: '2026-12-20', locale: 'en' } })
    expect(w.get('[data-testid="task-a1"]').text()).toContain('overdue')
    await w.get('[data-testid="task-input"]').setValue('Eier !low #bio')
    await w.get('form').trigger('submit')
    expect(w.emitted('add')).toEqual([[{ text: 'Eier', priority: 'low', due: null, tags: ['bio'] }]])
    await w.get('[data-testid="task-toggle-b2"]').trigger('change')
    expect(w.emitted('toggle')).toEqual([['b2', false]])
    await w.get('[data-testid="task-b2"] [aria-label="Move up"]').trigger('click')
    expect(w.emitted('reorder')).toEqual([[['b2', 'a1']]])
  })

  it('filters open tasks', async () => {
    const w = mount(TaskListEditor, { global, props: { items } })
    await w.findAll('.tasks__filter button')[0]!.trigger('click')
    expect(w.findAll('.tasks__row')).toHaveLength(1)
    expect(w.find('[data-testid="task-input"]').exists()).toBe(false)
  })
})

describe('LedgerTable / CategoryBreakdown / MonthSwitcher', () => {
  it('sums in cents', () => {
    const entries = [
      { id: 'a', date: '2026-12-01', description: 'Lohn', category: 'Einkommen', amount: 100.1, kind: 'income' as const },
      { id: 'b', date: '2026-12-02', description: 'Kaffee', category: 'Restaurant', amount: 0.2, kind: 'expense' as const },
      { id: 'c', date: '2026-12-03', description: 'Brot', category: 'Lebensmittel', amount: 0.1, kind: 'expense' as const },
    ]
    const w = mount(LedgerTable, { props: { entries, locale: 'de-CH', editable: true } })
    expect(w.get('[data-testid="ledger-balance"]').text().replace(/\s/g, ' ')).toBe('Balance CHF 99.80')
    expect(w.findAll('tbody tr')).toHaveLength(3)
  })

  it('shows category shares', () => {
    const w = mount(CategoryBreakdown, { props: { categories: [{ category: 'Wohnen', amount: 1850, share: 0.75 }], locale: 'en' } })
    expect(w.get('[data-testid="category-Wohnen"]').text()).toContain('75 %')
  })

  it('switches months up to the limit', async () => {
    const w = mount(MonthSwitcher, { props: { modelValue: '2026-12', max: '2026-12', locale: 'en' } })
    expect(w.get('[data-testid="month-label"]').text()).toBe('December 2026')
    expect(w.get('[data-testid="month-next"]').attributes('disabled')).toBeDefined()
    await w.get('[data-testid="month-prev"]').trigger('click')
    expect(w.emitted('update:modelValue')).toEqual([['2026-11']])
  })
})
