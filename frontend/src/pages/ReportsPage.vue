<script setup lang="ts">
import { onMounted, ref } from 'vue';

import { fetchSummaryReport } from '@/api/endpoints';
import type { SummaryReport } from '@/types';

const loading = ref(false);
const report = ref<SummaryReport | null>(null);

async function load() {
  loading.value = true;
  try {
    report.value = await fetchSummaryReport();
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  await load();
});
</script>

<template>
  <v-row dense v-if="report">
    <v-col cols="12" md="3">
      <v-card color="primary" variant="tonal">
        <v-card-title>Total Accounts</v-card-title>
        <v-card-text class="text-h4">{{ report.total_accounts }}</v-card-text>
      </v-card>
    </v-col>
    <v-col cols="12" md="3">
      <v-card color="error" variant="tonal">
        <v-card-title>Dead Count</v-card-title>
        <v-card-text class="text-h4">{{ report.dead_count }}</v-card-text>
      </v-card>
    </v-col>
    <v-col cols="12" md="3">
      <v-card color="secondary" variant="tonal">
        <v-card-title>Statuses</v-card-title>
        <v-card-text class="text-h4">{{ report.by_status.length }}</v-card-text>
      </v-card>
    </v-col>
    <v-col cols="12" md="3">
      <v-card color="accent" variant="tonal">
        <v-card-title>Users with Accounts</v-card-title>
        <v-card-text class="text-h4">{{ report.by_user.length }}</v-card-text>
      </v-card>
    </v-col>

    <v-col cols="12" md="6">
      <v-card :loading="loading">
        <v-card-title>Status Breakdown</v-card-title>
        <v-data-table
          :headers="[
            { title: 'Status', key: 'status_label' },
            { title: 'Count', key: 'count' },
          ]"
          :items="report.by_status"
          density="comfortable"
          hide-default-footer
        />
      </v-card>
    </v-col>

    <v-col cols="12" md="6">
      <v-card :loading="loading">
        <v-card-title>User Breakdown</v-card-title>
        <v-data-table
          :headers="[
            { title: 'User', key: 'username' },
            { title: 'Count', key: 'count' },
          ]"
          :items="report.by_user"
          density="comfortable"
          hide-default-footer
        />
      </v-card>
    </v-col>
  </v-row>
</template>
