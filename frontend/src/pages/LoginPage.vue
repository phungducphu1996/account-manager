<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';

import { useAuthStore } from '@/stores/auth';

const auth = useAuthStore();
const router = useRouter();

const username = ref('');
const password = ref('');
const loading = ref(false);
const errorMessage = ref('');

async function submit() {
  loading.value = true;
  errorMessage.value = '';
  try {
    await auth.login(username.value, password.value);
    await router.push('/accounts');
  } catch {
    errorMessage.value = 'Invalid credentials.';
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <v-app>
    <v-main class="login-main d-flex align-center justify-center">
      <v-card width="460" class="login-card">
        <v-card-title class="text-h4 d-flex align-center ga-2">
          <v-icon icon="mdi-weather-sunny" color="primary" />
          Etsy Team Login
        </v-card-title>
        <v-card-subtitle class="mt-1">Use your admin-created account</v-card-subtitle>
        <v-card-text>
          <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-3">{{ errorMessage }}</v-alert>
          <v-form @submit.prevent="submit">
            <v-text-field v-model="username" label="Username" variant="outlined" density="comfortable" required />
            <v-text-field
              v-model="password"
              type="password"
              label="Password"
              variant="outlined"
              density="comfortable"
              required
            />
            <v-btn type="submit" color="primary" block :loading="loading" size="large">Sign In</v-btn>
          </v-form>
        </v-card-text>
      </v-card>
    </v-main>
  </v-app>
</template>

<style scoped>
.login-main {
  padding: 20px;
}

.login-card {
  border-width: 3px !important;
}
</style>
