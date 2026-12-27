// -----------------------------------------------------------------------------
// Markdown rendering: raw HTML disabled (no XSS through notes), safe links only
// -----------------------------------------------------------------------------
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({ html: false, linkify: true, breaks: false, typographer: false })

// Only http(s), mailto and relative links (markdown-it already blocks javascript:/data:)
const defaultValidate = md.validateLink.bind(md)
md.validateLink = (url: string) => defaultValidate(url) && (/^(https?:|mailto:|#|\/|\.)/i.test(url) || !/^[a-z][a-z0-9+.-]*:/i.test(url))

const defaultLinkOpen = md.renderer.rules.link_open ?? ((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options))
md.renderer.rules.link_open = (tokens, idx, options, env, self) => {
  const href = tokens[idx]!.attrGet('href') ?? ''
  if (/^https?:/i.test(href)) {
    tokens[idx]!.attrSet('target', '_blank')
    tokens[idx]!.attrSet('rel', 'noopener noreferrer')
  }
  return defaultLinkOpen(tokens, idx, options, env, self)
}

// GitHub task lists: "- [ ]" / "- [x]" become read-only checkboxes
md.core.ruler.after('inline', 'task-lists', (state) => {
  const tokens = state.tokens
  for (let i = 2; i < tokens.length; i++) {
    const inline = tokens[i]!
    if (inline.type !== 'inline' || tokens[i - 1]!.type !== 'paragraph_open' || tokens[i - 2]!.type !== 'list_item_open') continue
    const match = /^\[([ xX])\]\s+/.exec(inline.content)
    if (!match || !inline.children?.length) continue
    const first = inline.children[0]!
    first.content = first.content.replace(/^\[[ xX]\]\s+/, '')
    const box = new state.Token('html_inline', '', 0)
    box.content = `<input type="checkbox" disabled${match[1] === ' ' ? '' : ' checked'} class="md-task"> `
    inline.children.unshift(box)
    tokens[i - 2]!.attrJoin('class', 'md-task-item')
  }
})

export function renderMarkdown(source: string): string {
  return md.render(source)
}
