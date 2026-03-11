<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useDisplay } from 'vuetify';

import { useAuthStore } from '@/stores/auth';

const display = useDisplay();
const isMobile = computed(() => display.mdAndDown.value);
const drawer = ref(!isMobile.value);
const rail = ref(false);
const auth = useAuthStore();
const router = useRouter();
const route = useRoute();

const navItems = computed(() => {
  const base = [
    { title: 'Accounts', icon: 'mdi-account-box-multiple-outline', to: '/accounts' },
    { title: 'Reports', icon: 'mdi-chart-box-outline', to: '/reports' },
  ];

  if (auth.isAdmin) {
    base.splice(1, 0,
      { title: 'Users', icon: 'mdi-account-group-outline', to: '/users' },
      { title: 'Proxies', icon: 'mdi-lan-connect', to: '/proxies' },
      { title: 'Status Options', icon: 'mdi-tag-multiple-outline', to: '/status-options' },
    );
  }

  return base;
});

function logout() {
  auth.logout();
  router.push('/login');
}

function toggleSidebar() {
  if (isMobile.value) {
    drawer.value = !drawer.value;
    return;
  }
  rail.value = !rail.value;
}

watch(isMobile, (mobile) => {
  if (mobile) {
    drawer.value = false;
    rail.value = false;
    return;
  }
  drawer.value = true;
});

watch(
  () => route.fullPath,
  () => {
    if (isMobile.value) {
      drawer.value = false;
    }
  },
);
</script>

<template>
  <v-app>
    <v-layout class="app-layout">
      <v-navigation-drawer
        v-model="drawer"
        color="transparent"
        :permanent="!isMobile"
        :temporary="isMobile"
        :scrim="isMobile"
        :rail="!isMobile && rail"
        rail-width="76"
        :width="isMobile ? 300 : 260"
        class="app-drawer"
      >
        <v-list>
          <v-list-item
            :title="rail && !isMobile ? 'Etsy' : 'Etsy Manager'"
            :subtitle="rail && !isMobile ? undefined : 'Team Dashboard'"
            class="drawer-brand"
          >
            <template #prepend>
              <v-icon icon="mdi-weather-sunny" color="primary" size="22" />
            </template>
          </v-list-item>
        </v-list>
        <v-divider />
        <v-list nav density="comfortable">
          <v-list-item
            v-for="item in navItems"
            :key="item.to"
            :title="item.title"
            :prepend-icon="item.icon"
            :to="item.to"
            :active="route.path.startsWith(item.to)"
            class="drawer-link"
          />
        </v-list>
      </v-navigation-drawer>

      <v-main class="app-main">
        <div class="workspace-shell">
          <v-toolbar class="app-topbar" flat>
            <v-btn icon="mdi-menu" variant="text" @click="toggleSidebar" />
            <v-toolbar-title>Etsy Account Manager</v-toolbar-title>
            <v-spacer />
            <v-chip variant="tonal" color="secondary" class="mr-3 user-chip">
              {{ auth.user?.username }} ({{ auth.user?.role }})
            </v-chip>
            <v-btn variant="flat" color="primary" @click="logout">Logout</v-btn>
          </v-toolbar>

          <v-container fluid class="py-4 full-height workspace-content">
            <router-view />
          </v-container>
        </div>
      </v-main>
    </v-layout>
  </v-app>
</template>

<style scoped>
.app-layout {
  min-height: 100vh;
}

.app-main {
  padding-top: 18px;
  padding-right: calc(var(--v-layout-right, 0px) + 18px);
  padding-bottom: 18px;
  padding-left: calc(var(--v-layout-left, 0px) + 18px);
}

.workspace-shell {
  min-height: calc(100vh - 36px);
  background: #fffae5;
  border: 3px solid #121212;
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0 24px 48px rgba(0, 0, 0, 0.34);
}

.workspace-content {
  background: #fffae5;
}

.app-topbar {
  border-bottom: 2px solid #121212;
  background: #fffae5 !important;
}

.user-chip {
  border: 1.5px solid #111;
  font-weight: 600;
}

.app-drawer {
  border: 3px solid #111;
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.42);
}

.app-drawer :deep(.v-navigation-drawer__content) {
  background: linear-gradient(170deg, #0d0d0d 0%, #171717 100%);
  padding: 14px 10px;
  box-sizing: border-box;
}

.drawer-brand {
  color: #fffae5 !important;
  padding-top: 14px;
  padding-bottom: 14px;
}

.drawer-link {
  color: #f5f5f5 !important;
  border-radius: 14px;
  margin: 4px 8px;
  border: 1px solid transparent;
}

.drawer-link:deep(.v-list-item__overlay) {
  opacity: 0;
}

.drawer-link:deep(.v-list-item-title) {
  font-weight: 600;
}

.drawer-link.v-list-item--active {
  background: rgba(235, 123, 38, 0.22);
  border-color: rgba(255, 206, 98, 0.6);
}

.drawer-link.v-list-item--active :deep(.v-list-item-title),
.drawer-link.v-list-item--active :deep(.v-icon) {
  color: #ffce62;
}
</style>
