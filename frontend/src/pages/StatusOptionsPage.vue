<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';

import { createStatusOption, deleteStatusOption, fetchStatusOptions, updateStatusOption } from '@/api/endpoints';
import type { StatusOption } from '@/types';

const loading = ref(false);
const rows = ref<StatusOption[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(50);

const dialog = ref(false);
const editing = ref<StatusOption | null>(null);

const form = reactive({
  key: '',
  label: '',
  color: 'gray',
  is_active: true,
});

async function load() {
  loading.value = true;
  try {
    const data = await fetchStatusOptions(page.value, pageSize.value);
    rows.value = data.items;
    total.value = data.total;
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editing.value = null;
  form.key = '';
  form.label = '';
  form.color = 'gray';
  form.is_active = true;
  dialog.value = true;
}

function openEdit(item: StatusOption) {
  editing.value = item;
  form.key = item.key;
  form.label = item.label;
  form.color = item.color;
  form.is_active = item.is_active;
  dialog.value = true;
}

async function save() {
  if (editing.value) {
    await updateStatusOption(editing.value.id, {
      label: form.label,
      color: form.color,
      is_active: form.is_active,
    });
  } else {
    await createStatusOption({
      key: form.key,
      label: form.label,
      color: form.color,
      is_active: form.is_active,
    });
  }
  dialog.value = false;
  await load();
}

async function remove(item: StatusOption) {
  await deleteStatusOption(item.id);
  await load();
}

onMounted(async () => {
  await load();
});
</script>

<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span class="text-h6">Status Options</span>
      <v-spacer />
      <v-btn color="primary" prepend-icon="mdi-plus" @click="openCreate">Create Status</v-btn>
    </v-card-title>

    <v-data-table-server
      :headers="[
        { title: 'Key', key: 'key' },
        { title: 'Label', key: 'label' },
        { title: 'Color', key: 'color' },
        { title: 'Active', key: 'is_active' },
        { title: '', key: 'actions', sortable: false },
      ]"
      :items="rows"
      :loading="loading"
      :items-length="total"
      v-model:page="page"
      v-model:items-per-page="pageSize"
      @update:page="load"
      @update:items-per-page="load"
    >
      <template #item.color="{ item }">
        <v-chip :color="item.color" variant="tonal">{{ item.color }}</v-chip>
      </template>

      <template #item.is_active="{ item }">
        <v-chip :color="item.is_active ? 'success' : 'error'" size="small">{{ item.is_active ? 'Active' : 'Inactive' }}</v-chip>
      </template>

      <template #item.actions="{ item }">
        <v-btn icon="mdi-pencil-outline" variant="text" size="small" @click="openEdit(item)" />
        <v-btn icon="mdi-delete-outline" variant="text" size="small" color="error" @click="remove(item)" />
      </template>
    </v-data-table-server>
  </v-card>

  <v-dialog v-model="dialog" max-width="520">
    <v-card>
      <v-card-title>{{ editing ? 'Edit Status' : 'Create Status' }}</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.key" :disabled="Boolean(editing)" label="Key" />
        <v-text-field v-model="form.label" label="Label" />
        <v-text-field v-model="form.color" label="Color" />
        <v-switch v-model="form.is_active" label="Active" inset />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
