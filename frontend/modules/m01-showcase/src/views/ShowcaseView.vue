<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useDisplay } from 'vuetify'
import { catalog, CATEGORY_ORDER, findEntry, type CatalogEntry } from '../catalog'
import CustomDemo from '../components/CustomDemo.vue'
import FrameworkDemo from '../components/FrameworkDemo.vue'

const { t, te } = useI18n()
const route = useRoute()
const router = useRouter()
const { mdAndUp } = useDisplay()

const search = ref('')

const current = computed<CatalogEntry | undefined>(() => {
  const { source, name } = route.params
  return typeof source === 'string' && typeof name === 'string' ? findEntry(source, name) : undefined
})

const groups = computed(() => {
  const q = search.value.trim().toLowerCase()
  return CATEGORY_ORDER.map((category) => ({
    category,
    entries: catalog.filter((e) => e.category === category && (!q || e.name.toLowerCase().includes(q))),
  })).filter((g) => g.entries.length > 0)
})

const counts = computed(() =>
  CATEGORY_ORDER.map((category) => ({
    category,
    count: catalog.filter((e) => e.category === category).length,
    first: catalog.find((e) => e.category === category),
  })),
)

const description = (e: CatalogEntry) =>
  te(`showcase.descriptions.${e.name}`) ? t(`showcase.descriptions.${e.name}`) : undefined

function open(e: CatalogEntry): void {
  void router.push({ name: 'showcase-item', params: { source: e.source, name: e.name } })
}

const SOURCE_COLOR = { custom: 'primary', vue: 'success', vuetify: 'info' } as const
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="mb-4">
      <h1 class="text-headline-small">{{ t('showcase.title') }}</h1>
      <div class="text-body-medium text-medium-emphasis">{{ t('showcase.subtitle', { count: catalog.length }) }}</div>
    </div>

    <v-row>
      <!-- Navigation ------------------------------------------------------>
      <v-col cols="12" md="4" lg="3">
        <v-card border flat class="showcase-nav" :class="{ 'showcase-nav--sticky': mdAndUp }">
          <v-card-text class="pb-0">
            <v-text-field
              v-model="search"
              :label="t('showcase.search')"
              prepend-inner-icon="mdi-magnify"
              density="compact"
              hide-details
              clearable
              maxlength="60"
              data-testid="showcase-search"
            />
          </v-card-text>
          <v-list density="compact" nav class="showcase-nav__list" data-testid="showcase-nav">
            <v-list-item :to="{ name: 'showcase' }" exact prepend-icon="mdi-view-grid" :title="t('showcase.overview')" />
            <template v-for="g in groups" :key="g.category">
              <v-list-subheader>{{ t(`showcase.categories.${g.category}`) }} ({{ g.entries.length }})</v-list-subheader>
              <v-list-item
                v-for="e in g.entries"
                :key="`${e.source}-${e.name}`"
                :to="{ name: 'showcase-item', params: { source: e.source, name: e.name } }"
                :title="e.name"
                color="primary"
              >
                <template v-if="e.labs" #append>
                  <v-chip size="x-small" color="warning" variant="tonal">{{ t('showcase.labs') }}</v-chip>
                </template>
              </v-list-item>
            </template>
            <v-list-item v-if="groups.length === 0" :title="t('showcase.noResults')" disabled />
          </v-list>
        </v-card>
      </v-col>

      <!-- Content ----------------------------------------------------------->
      <v-col cols="12" md="8" lg="9">
        <template v-if="current">
          <div class="d-flex align-center flex-wrap ga-2 mb-2">
            <h2 class="text-title-large" data-testid="showcase-title">{{ current.name }}</h2>
            <v-chip size="small" :color="SOURCE_COLOR[current.source]" variant="tonal">{{ t(`showcase.source.${current.source}`) }}</v-chip>
            <v-chip v-if="current.labs" size="small" color="warning" variant="tonal">{{ t('showcase.labs') }}</v-chip>
            <v-spacer />
            <v-btn
              v-if="current.docsUrl"
              :href="current.docsUrl"
              target="_blank"
              rel="noopener noreferrer"
              variant="text"
              size="small"
              append-icon="mdi-open-in-new"
            >
              {{ t('showcase.docs') }}
            </v-btn>
          </div>
          <p v-if="description(current)" class="text-body-medium text-medium-emphasis mb-4">{{ description(current) }}</p>
          <CustomDemo v-if="current.source === 'custom'" :entry="current" />
          <FrameworkDemo v-else :entry="current" />
        </template>

        <template v-else-if="route.name === 'showcase-item'">
          <v-empty-state icon="mdi-help-circle-outline" :title="t('showcase.noResults')" />
        </template>

        <!-- Overview -->
        <v-row v-else density="compact">
          <v-col v-for="c in counts" :key="c.category" cols="12" sm="6" xl="4">
            <v-card border flat class="h-100" :data-testid="`category-${c.category}`" @click="c.first && open(c.first)">
              <v-card-item>
                <v-card-title>{{ t(`showcase.categories.${c.category}`) }}</v-card-title>
                <v-card-subtitle>{{ c.count }} {{ t('showcase.components') }}</v-card-subtitle>
              </v-card-item>
              <v-card-text class="d-flex flex-wrap ga-1">
                <v-chip
                  v-for="e in catalog.filter((x) => x.category === c.category).slice(0, 8)"
                  :key="e.name"
                  size="small"
                  variant="tonal"
                  :color="SOURCE_COLOR[e.source]"
                  @click.stop="open(e)"
                >
                  {{ e.name }}
                </v-chip>
              </v-card-text>
            </v-card>
          </v-col>
        </v-row>
      </v-col>
    </v-row>
  </v-container>
</template>

<style scoped>
.showcase-nav--sticky {
  position: sticky;
  top: 80px;
}
.showcase-nav__list {
  max-height: calc(100vh - 220px);
  overflow-y: auto;
}
</style>
