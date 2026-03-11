<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';

import { createUser, deleteUser, fetchUsers, updateUser } from '@/api/endpoints';
import type { User } from '@/types';

const loading = ref(false);
const users = ref<User[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);

const dialog = ref(false);
const editingId = ref<string | null>(null);

const form = reactive({
  username: '',
  password: '',
  role: 'user' as 'admin' | 'user',
  is_active: true,
});

async function load() {
  loading.value = true;
  try {
    const data = await fetchUsers(page.value, pageSize.value);
    users.value = data.items;
    total.value = data.total;
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editingId.value = null;
  form.username = '';
  form.password = '';
  form.role = 'user';
  form.is_active = true;
  dialog.value = true;
}

function openEdit(item: User) {
  editingId.value = item.id;
  form.username = item.username;
  form.password = '';
  form.role = item.role;
  form.is_active = item.is_active;
  dialog.value = true;
}

async function save() {
  if (editingId.value) {
    await updateUser(editingId.value, {
      role: form.role,
      is_active: form.is_active,
      password: form.password || undefined,
    });
  } else {
    await createUser({
      username: form.username,
      password: form.password,
      role: form.role,
      is_active: form.is_active,
    });
  }

  dialog.value = false;
  await load();
}

async function remove(item: User) {
  await deleteUser(item.id);
  await load();
}

onMounted(async () => {
  await load();
});
</script>

<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span class="text-h6">Users</span>
      <v-spacer />
      <v-btn color="primary" prepend-icon="mdi-plus" @click="openCreate">Create User</v-btn>
    </v-card-title>

    <v-data-table-server
      :headers="[
        { title: 'Username', key: 'username' },
        { title: 'Role', key: 'role' },
        { title: 'Active', key: 'is_active' },
        { title: 'Created', key: 'created_at' },
        { title: '', key: 'actions', sortable: false },
      ]"
      :items="users"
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

      <template #item.created_at="{ item }">
        {{ new Date(item.created_at).toLocaleString() }}
      </template>

      <template #item.actions="{ item }">
        <v-btn icon="mdi-pencil-outline" variant="text" size="small" @click="openEdit(item)" />
        <v-btn icon="mdi-delete-outline" variant="text" size="small" color="error" @click="remove(item)" />
      </template>
    </v-data-table-server>
  </v-card>

  <v-dialog v-model="dialog" max-width="520">
    <v-card>
      <v-card-title>{{ editingId ? 'Edit User' : 'Create User' }}</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.username" :disabled="Boolean(editingId)" label="Username" />
        <v-text-field v-model="form.password" type="password" :label="editingId ? 'New Password (optional)' : 'Password'" />
        <v-select v-model="form.role" :items="['admin', 'user']" label="Role" />
        <v-switch v-model="form.is_active" label="Active" inset color="primary" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
