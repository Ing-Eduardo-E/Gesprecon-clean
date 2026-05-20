/**
 * Configuración de Vitest para el módulo de nómina
 */

import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  testEnvironment: 'jsdom',
  setupFiles: [path.resolve(__dirname, './setup.tsx')],
  testMatch: [
    '**/*.test.{js,ts,tsx}',
    '**/*.spec.{js,ts,tsx}'
  ],
  exclude: [
    'node_modules/',
    'dist/',
    '**/*.d.ts'
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, '../../../../'),
    },
  },
  globals: {
    'vi': {
      stubAllEnvs: true,
    },
  },
  coverage: {
    reporter: ['text', 'json', 'html'],
    exclude: [
      'node_modules/',
      'src/__tests__/',
      '**/*.d.ts',
      '**/*.config.{js,ts}',
      '**/setupFiles.{js,ts}',
    ],
    thresholds: {
      global: {
        branches: 80,
        functions: 80,
        lines: 80,
        statements: 80,
      },
    },
  },
})