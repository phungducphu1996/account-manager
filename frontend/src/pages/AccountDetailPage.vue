<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { useRoute } from 'vue-router';

import {
  assignProxy,
  assignUser,
  fetchAccount,
  fetchProxies,
  fetchStatusOptions,
  fetchUsers,
  patchAccount,
} from '@/api/endpoints';
import { useAuthStore } from '@/stores/auth';
import type { Account, ProxyItem, StatusOption, User } from '@/types';

const route = useRoute();
const auth = useAuthStore();

const loading = ref(false);
const saving = ref(false);
const account = ref<Account | null>(null);
const statuses = ref<StatusOption[]>([]);
const users = ref<User[]>([]);
const proxies = ref<ProxyItem[]>([]);

const form = reactive({
  status_id: 0,
  note: '',
  two_fa: '',
  city_login: '',
  assigned_user_id: '' as string | '',
  proxy_id: null as number | null,
});

function fillForm() {
  if (!account.value) {
    return;
  }
  form.status_id = account.value.status_id;
  form.note = account.value.note ?? '';
  form.two_fa = account.value.two_fa ?? '';
  form.city_login = account.value.city_login ?? '';
  form.assigned_user_id = account.value.assigned_user_id ?? '';
  form.proxy_id = account.value.proxy_id;
}

async function load() {
  const id = Number(route.params.id);
  loading.value = true;
  try {
    const [accountData, statusData] = await Promise.all([
      fetchAccount(id),
      fetchStatusOptions(1, 100),
    ]);
    account.value = accountData;
    statuses.value = statusData.items;

    if (auth.isAdmin) {
      const [userData, proxyData] = await Promise.all([fetchUsers(1, 100), fetchProxies(1, 200)]);
      users.value = userData.items;
      proxies.value = proxyData.items;
    }

    fillForm();
  } finally {
    loading.value = false;
  }
}

async function save() {
  if (!account.value) {
    return;
  }
  saving.value = true;
  try {
    await patchAccount(account.value.id, {
      status_id: form.status_id,
      note: form.note,
      two_fa: form.two_fa,
      city_login: form.city_login,
    });

    if (auth.isAdmin) {
      await Promise.all([
        assignUser(account.value.id, form.assigned_user_id || null),
        assignProxy(account.value.id, form.proxy_id),
      ]);
    }

    await load();
  } finally {
    saving.value = false;
  }
}

async function copyText(value: string | null | undefined) {
  if (!value) {
    return;
  }
  await navigator.clipboard.writeText(value);
}

onMounted(async () => {
  await load();
});
</script>

<template>
  <v-card :loading="loading">
    <v-card-title class="d-flex align-center ga-2">
      <span class="text-h6">Account Detail</span>
      <v-spacer />
      <v-chip color="primary" variant="tonal">ID: {{ account?.id }}</v-chip>
    </v-card-title>

    <v-card-text v-if="account">
      <v-row dense>
        <v-col cols="12" md="6">
          <v-text-field :model-value="account.mail" label="Mail" readonly append-icon="mdi-content-copy" @click:append="copyText(account.mail)" />
        </v-col>
        <v-col cols="12" md="6">
          <v-text-field :model-value="account.pass" label="Pass" readonly append-icon="mdi-content-copy" @click:append="copyText(account.pass)" />
        </v-col>
      </v-row>

      <v-row dense>
        <v-col cols="12" md="6">
          <v-text-field
            :model-value="account.proxy_string || '-'"
            label="Proxy String"
            readonly
            append-icon="mdi-content-copy"
            @click:append="copyText(account.proxy_string || '')"
          />
        </v-col>
        <v-col cols="12" md="6">
          <v-text-field :model-value="account.account_type || '-'" label="Account Type" readonly />
        </v-col>
      </v-row>

      <v-divider class="my-3" />

      <v-row dense>
        <v-col cols="12" md="3">
          <v-select v-model="form.status_id" :items="statuses" item-title="label" item-value="id" label="Status" />
        </v-col>
        <v-col cols="12" md="3">
          <v-text-field v-model="form.city_login" label="City Login" />
        </v-col>
        <v-col cols="12" md="3">
          <v-text-field v-model="form.two_fa" label="2FA" />
        </v-col>
        <v-col cols="12" md="3" v-if="auth.isAdmin">
          <v-select
            v-model="form.assigned_user_id"
            :items="users"
            item-title="username"
            item-value="id"
            clearable
            label="Assigned User"
          />
        </v-col>
      </v-row>

      <v-row dense v-if="auth.isAdmin">
        <v-col cols="12" md="4">
          <v-select
            v-model="form.proxy_id"
            :items="proxies"
            item-title="host"
            item-value="id"
            clearable
            label="Proxy"
          >
            <template #item="{ item, props }">
              <v-list-item v-bind="props" :title="`${item.raw.host}:${item.raw.port}`" :subtitle="item.raw.provider" />
            </template>
          </v-select>
        </v-col>
      </v-row>

      <v-textarea v-model="form.note" label="Note" rows="4" />
    </v-card-text>

    <v-card-actions>
      <v-spacer />
      <v-btn color="primary" :loading="saving" @click="save">Save</v-btn>
    </v-card-actions>
  </v-card>
</template>
