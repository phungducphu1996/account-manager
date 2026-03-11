import 'vuetify/styles';
import '@mdi/font/css/materialdesignicons.css';

import { createVuetify } from 'vuetify';
import * as components from 'vuetify/components';
import * as directives from 'vuetify/directives';

const vuetify = createVuetify({
  components,
  directives,
  theme: {
    defaultTheme: 'taskerBlend',
    themes: {
      taskerBlend: {
        dark: false,
        colors: {
          primary: '#EB7B26',
          secondary: '#FFCE62',
          accent: '#FC95B4',
          surface: '#FFFAE5',
          background: '#060606',
          error: '#E5484D',
          success: '#0BC56D',
          warning: '#FFCE62',
          info: '#FCA5A5',
        },
      },
    },
  },
});

export default vuetify;
