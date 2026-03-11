import { createApp } from 'vue';

import App from '@/App.vue';
import { setupUnauthorizedHandler } from '@/api/http';
import vuetify from '@/plugins/vuetify';
import router from '@/router';
import { useAuthStore } from '@/stores/auth';
import { pinia } from '@/stores';
import '@/styles.css';

const app = createApp(App);

app.use(pinia);
app.use(router);
app.use(vuetify);

setupUnauthorizedHandler(() => {
  const auth = useAuthStore(pinia);
  auth.logout();
  router.push({ name: 'login' });
});

app.mount('#app');
