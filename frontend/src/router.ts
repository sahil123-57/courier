import { createRouter, createWebHistory } from 'vue-router'

export const router = createRouter({
  // The same path as `frontendRoute` in vite.config.ts
  history: createWebHistory('/courier'),
  routes: [
    { path: '/', name: 'Dashboard', component: () => import('./pages/Dashboard.vue') },
    { path: '/book', name: 'NewBooking', component: () => import('./pages/NewBooking.vue') },
    { path: '/analytics', name: 'Analytics', component: () => import('./pages/Analytics.vue') },
    { path: '/track/:name', name: 'Tracking', component: () => import('./pages/Tracking.vue'), props: true },
    { path: '/label/:name', name: 'Label', component: () => import('./pages/Label.vue'), props: true },
    { path: '/scan', name: 'Scanner', component: () => import('./pages/Scanner.vue') },
    { path: '/route', name: 'Route', component: () => import('./pages/Route.vue') },
    { path: '/ops', name: 'Operations', component: () => import('./pages/Operations.vue') },
    { path: '/:path(.*)*', name: 'NotFound', component: () => import('./pages/NotFound.vue') },
  ],
})
