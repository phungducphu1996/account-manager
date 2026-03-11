import { createRouter, createWebHistory } from 'vue-router';

import AppLayout from '@/components/layout/AppLayout.vue';
import AccountDetailPage from '@/pages/AccountDetailPage.vue';
import AccountsPage from '@/pages/AccountsPage.vue';
import LoginPage from '@/pages/LoginPage.vue';
import ProxiesPage from '@/pages/ProxiesPage.vue';
import ReportsPage from '@/pages/ReportsPage.vue';
import StatusOptionsPage from '@/pages/StatusOptionsPage.vue';
import UsersPage from '@/pages/UsersPage.vue';
import { useAuthStore } from '@/stores/auth';
import { pinia } from '@/stores';

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: LoginPage,
      meta: { guestOnly: true },
    },
    {
      path: '/',
      component: AppLayout,
      meta: { requiresAuth: true },
      children: [
        { path: '', redirect: '/accounts' },
        { path: '/accounts', name: 'accounts', component: AccountsPage, meta: { requiresAuth: true } },
        {
          path: '/accounts/:id',
          name: 'account-detail',
          component: AccountDetailPage,
          meta: { requiresAuth: true },
        },
        { path: '/users', name: 'users', component: UsersPage, meta: { requiresAuth: true, adminOnly: true } },
        { path: '/proxies', name: 'proxies', component: ProxiesPage, meta: { requiresAuth: true, adminOnly: true } },
        {
          path: '/status-options',
          name: 'status-options',
          component: StatusOptionsPage,
          meta: { requiresAuth: true, adminOnly: true },
        },
        { path: '/reports', name: 'reports', component: ReportsPage, meta: { requiresAuth: true } },
      ],
    },
  ],
});

router.beforeEach(async (to, _from, next) => {
  const auth = useAuthStore(pinia);
  if (!auth.initialized) {
    auth.hydrate();
    if (auth.token) {
      await auth.refreshMe();
    }
  }

  const requiresAuth = to.matched.some((record) => record.meta.requiresAuth);
  const guestOnly = to.matched.some((record) => record.meta.guestOnly);
  const adminOnly = to.matched.some((record) => record.meta.adminOnly);

  if (requiresAuth && !auth.isAuthenticated) {
    next({ name: 'login' });
    return;
  }

  if (guestOnly && auth.isAuthenticated) {
    next({ name: 'accounts' });
    return;
  }

  if (adminOnly && !auth.isAdmin) {
    next({ name: 'accounts' });
    return;
  }

  next();
});

export default router;
