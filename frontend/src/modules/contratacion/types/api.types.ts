/**
 * Tipo helper para errores de Axios/DRF
 * Permite acceder a error.response?.data?.error con tipado seguro
 */
export interface ApiError extends Error {
    response?: {
        data?: {
            error?: string;
            detail?: string;
            message?: string;
            [key: string]: unknown;
        };
        status?: number;
    };
}
