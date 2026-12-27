import type { Role } from '@app/api'
import type { AppModule } from '@app/core'
import { createRouter, createWebHistory, type RouteRecordRaw, type Router } from 'vue-router'
import ShellLayout from './layouts/ShellLayout.vue'
import { useAuthStore } from '@app/core'
import { ensureComponentDefaults } from './componentDefaults'

declare module 'vue-router' {
  interface RouteMeta {
    public?: boolean
    roles?: Role[]
    moduleId?: string
  }
}

export function createAppRouter(modules: readonly AppModule[]): Router {
  const moduleRoutes: RouteRecordRaw[] = modules.map((m) => ({
    path: m.id,
    meta: { moduleId: m.id, roles: m.roles },
    children: m.routes,
  }))

  const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
      { path: '/login', name: 'login', component: () => import('./views/LoginView.vue'), meta: { public: true } },
      {
        path: '/',
        component: ShellLayout,
        children: [
          { path: '', redirect: `/${modules[0]?.id ?? 'login'}` },
          ...moduleRoutes,
          { path: 'forbidden', name: 'forbidden', component: () => import('./views/ErrorView.vue'), props: { kind: 'forbidden' } },
          { path: ':pathMatch(.*)*', name: 'not-found', component: () => import('./views/ErrorView.vue'), props: { kind: 'notFound' } },
        ],
      },
    ],
    scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
  })

  router.beforeEach(async (to) => {
    const auth = useAuthStore()
    await auth.init()

    if (to.meta.public) return auth.isAuthenticated && to.name === 'login' ? '/' : true
    if (!auth.isAuthenticated) return { name: 'login', query: { redirect: to.fullPath } }
    await ensureComponentDefaults()

    // Roles from all matched records (module + route level) must be satisfied.
    const required = to.matched.flatMap((r) => r.meta.roles ?? [])
    if (required.length > 0 && !required.includes(auth.user!.role)) return { name: 'forbidden' }
    return true
  })

  return router
}
