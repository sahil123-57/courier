import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

export default defineConfig({
  plugins: [
    frappeui({
      frontendRoute: '/courier',
      buildConfig: {
        outDir: '../courier/public/frontend',
        baseUrl: '/assets/courier/frontend/',
        indexHtmlPath: '../courier/www/courier.html',
        emptyOutDir: true,
      },
    }),
    vue(),
  ],
  // frappe-ui ships TypeScript source that uses package "#imports",
  // which the dev server's dependency pre-bundler cannot resolve.
  optimizeDeps: { exclude: ['frappe-ui'] },
})
