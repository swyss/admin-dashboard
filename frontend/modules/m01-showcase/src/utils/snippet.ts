import { toKebab } from '../catalog/types'

function attr(key: string, value: unknown): string | null {
  const name = toKebab(key)
  if (value === undefined || value === null || value === '') return null
  if (value === true) return name
  if (typeof value === 'string') return `${name}="${value.replace(/"/g, '&quot;')}"`
  return `:${name}="${JSON.stringify(value).replace(/"/g, "'")}"`
}

/** Generates a copyable template snippet for a custom component demo. */
export function buildSnippet(
  name: string,
  values: Record<string, unknown>,
  fixedKeys: readonly string[],
  hasModel: boolean,
): string {
  const attrs = [
    ...(hasModel ? ['v-model="value"'] : []),
    ...Object.entries(values)
      .map(([k, v]) => attr(k, v))
      .filter((a): a is string => a !== null),
    ...fixedKeys.map((k) => `:${toKebab(k)}="${k}"`),
  ]
  const imports = `import { ${name} } from '@app/components'`
  const body = attrs.length > 2 ? `<${name}\n  ${attrs.join('\n  ')}\n/>` : `<${name} ${attrs.join(' ')} />`
  const vars = [...(hasModel ? ['value'] : []), ...fixedKeys]
  const script = vars.length
    ? `<script setup lang="ts">\n${imports}\n\n// ${vars.join(', ')}: see showcase sample data\n</script>`
    : `<script setup lang="ts">\n${imports}\n</script>`
  return `${script}\n\n<template>\n  ${body.replace(/\n/g, '\n  ')}\n</template>\n`
}
