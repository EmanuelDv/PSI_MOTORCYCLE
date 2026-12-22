import { defineConfig, devices } from '@playwright/test'

// Fase 4: el recorrido a 375, 800 y 1280 px. Necesita PostgreSQL arriba y el ejemplo cargado
// (backend: docker compose up -d && manage.py cargar_ejemplo_ns400z).
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: 'http://127.0.0.1:5173',
    locale: 'es-CO',
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'celular-375', use: { ...devices['Desktop Chrome'], viewport: { width: 375, height: 740 }, hasTouch: true } },
    { name: 'tableta-800', use: { ...devices['Desktop Chrome'], viewport: { width: 800, height: 1000 } } },
    { name: 'computador-1280', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 900 } } },
  ],
  webServer: [
    {
      command: '../backend/.venv/bin/python ../backend/manage.py runserver 8000 --noreload',
      url: 'http://127.0.0.1:8000/api/usos/',
      reuseExistingServer: true,
    },
    {
      command: 'npm run dev -- --port 5173 --strictPort',
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: true,
    },
  ],
})
