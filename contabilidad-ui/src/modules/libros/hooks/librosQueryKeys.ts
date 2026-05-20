import type { ListarLibroParams } from '../services/librosService'

export const librosQueryKeys = {
  all: ['libros'] as const,
  libroMayor: (filters: ListarLibroParams = {}) =>
    [...librosQueryKeys.all, 'libro-mayor', filters] as const,
}
