import '@testing-library/jest-dom'
import { vi } from 'vitest'

// Suprimir logs ruidosos en tests
vi.spyOn(console, 'error').mockImplementation(() => {})
vi.spyOn(console, 'warn').mockImplementation(() => {})
