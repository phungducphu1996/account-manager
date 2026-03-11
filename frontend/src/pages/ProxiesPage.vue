<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';

import { createProxy, deleteProxy, fetchProxies, updateProxy } from '@/api/endpoints';
import type { ProxyItem } from '@/types';

const loading = ref(false);
const proxies = ref<ProxyItem[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);

const dialog = ref(false);
const editing = ref<ProxyItem | null>(null);

const form = reactive({
  provider: '',
  host: '',
  port: 0,
  username: '',
  password: '',
  city: '',
  note: '',
  is_active: true,
});

async function load() {
  loading.value = true;
  try {
    const data = await fetchProxies(page.value, pageSize.value);
    proxies.value = data.items;
    total.value = data.total;
  } finally {
    loading.value = false;
  }
}

function resetForm() {
  form.provider = '';
  form.host = '';
  form.port = 0;
  form.username = '';
  form.password = '';
  form.city = '';
  form.note = '';
  form.is_active = true;
}

function openCreate() {
  editing.value = null;
  resetForm();
  dialog.value = true;
}

function openEdit(item: ProxyItem) {
  editing.value = item;
  form.provider = item.provider;
  form.host = item.host;
  form.port = item.port;
  form.username = item.username ?? '';
  form.password = item.password ?? '';
  form.city = item.city ?? '';
  form.note = item.note ?? '';
  form.is_active = item.is_active;
  dialog.value = true;
}

async function save() {
  const payload = {
    provider: form.provider,
    host: form.host,
    port: Number(form.port),
    username: form.username || null,
    password: form.password || null,
    city: form.city || null,
    note: form.note || null,
    is_active: form.is_active,
  };

  if (editing.value) {
    await updateProxy(editing.value.id, payload);
  } else {
    await createProxy(payload);
  }

  dialog.value = false;
  await load();
}

async function remove(item: ProxyItem) {
  await deleteProxy(item.id);
  await load();
}

onMounted(async () => {
  await load();
});
</script>

<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span class="text-h6">Proxies</span>
      <v-spacer />
      <v-btn color="primary" prepend-icon="mdi-plus" @click="openCreate">Create Proxy</v-btn>
    </v-card-title>

    <v-data-table-server
      :headers="[
        { title: 'Provider', key: 'provider' },
        { title: 'Host', key: 'host' },
        { title: 'Port', key: 'port' },
        { title: 'City', key: 'city' },
        { title: 'Status', key: 'is_active' },
        { title: '', key: 'actions', sortable: false },
      ]"
      :items="proxies"
      :loading="loading"
      :items-length="total"
      v-model:page="page"
      v-model:items-per-page="pageSize"
      @update:page="load"
      @update:items-per-page="load"
    >
      <template #item.is_active="{ item }">
        <v-chip :color="item.is_active ? 'success' : 'error'" size="small">{{ item.is_active ? 'Active' : 'Inactive' }}</v-chip>
      </template>

      <template #item.actions="{ item }">
        <v-btn icon="mdi-pencil-outline" variant="text" size="small" @click="openEdit(item)" />
        <v-btn icon="mdi-delete-outline" variant="text" size="small" color="error" @click="remove(item)" />
      </template>
    </v-data-table-server>
  </v-card>

  <v-dialog v-model="dialog" max-width="700">
    <v-card>
      <v-card-title>{{ editing ? 'Edit Proxy' : 'Create Proxy' }}</v-card-title>
      <v-card-text>
        <v-row dense>
          <v-col cols="12" md="6"><v-text-field v-model="form.provider" label="Provider" /></v-col>
          <v-col cols="12" md="6"><v-text-field v-model="form.city" label="City" /></v-col>
          <v-col cols="12" md="8"><v-text-field v-model="form.host" label="Host" /></v-col>
          <v-col cols="12" md="4"><v-text-field v-model="form.port" type="number" label="Port" /></v-col>
          <v-col cols="12" md="6"><v-text-field v-model="form.username" label="Username" /></v-col>
          <v-col cols="12" md="6"><v-text-field v-model="form.password" label="Password" /></v-col>
          <v-col cols="12"><v-textarea v-model="form.note" label="Note" rows="2" /></v-col>
          <v-col cols="12"><v-switch v-model="form.is_active" label="Active" inset /></v-col>
        </v-row>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
