/** localStorage wrapper that tolerates disabled storage (private mode, sandboxed iframes). */
export const safeStorage = {
  get(key: string): string | null {
    try {
      return globalThis.localStorage?.getItem(key) ?? null
    } catch {
      return null
    }
  },
  set(key: string, value: string): void {
    try {
      globalThis.localStorage?.setItem(key, value)
    } catch {
      // Ignore: persistence is a convenience only
    }
  },
}
