<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{ code: string }>()
const { t } = useI18n()
const copied = ref(false)
let resetTimer: ReturnType<typeof setTimeout> | undefined
onBeforeUnmount(() => clearTimeout(resetTimer))

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(props.code)
    copied.value = true
    clearTimeout(resetTimer)
    resetTimer = setTimeout(() => (copied.value = false), 1500)
  } catch {
    // Clipboard may be unavailable (insecure context); user can select manually.
  }
}
</script>

<template>
  <div class="snippet">
    <v-btn
      class="snippet__copy"
      size="small"
      variant="tonal"
      :prepend-icon="copied ? 'mdi-check' : 'mdi-content-copy'"
      :color="copied ? 'success' : undefined"
      @click="copy"
    >
      {{ copied ? t('showcase.copied') : t('showcase.copy') }}
    </v-btn>
    <pre class="snippet__pre"><code>{{ code }}</code></pre>
  </div>
</template>

<style scoped>
.snippet {
  position: relative;
}
.snippet__copy {
  position: absolute;
  top: 8px;
  right: 8px;
}
.snippet__pre {
  margin: 0;
  padding: 16px;
  border-radius: 8px;
  overflow: auto;
  max-height: 520px;
  font-size: 12.5px;
  line-height: 1.5;
  background: rgba(var(--v-theme-on-surface), 0.05);
  border: 1px solid rgba(var(--v-theme-on-surface), 0.08);
}
</style>
