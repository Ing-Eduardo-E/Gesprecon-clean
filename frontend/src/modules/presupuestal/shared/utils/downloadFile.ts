import api from '@/services/api'

function sanitizeFileName(fileName: string): string {
  return fileName.replace(/[\\/:*?"<>|]/g, '_').trim()
}

function stripQuotes(value: string): string {
  const trimmed = value.trim()
  if (trimmed.startsWith('"') && trimmed.endsWith('"')) {
    return trimmed.slice(1, -1)
  }
  return trimmed
}

function decodeRFC5987Value(value: string): string {
  const parts = value.split("''", 2)
  const encodedPart = parts.length === 2 ? parts[1] : value
  try {
    return decodeURIComponent(encodedPart)
  } catch {
    return encodedPart
  }
}

export function extractFileNameFromContentDisposition(
  header: string | undefined,
  fallback: string,
): string {
  if (!header) return fallback

  const filenameStarMatch = header.match(/filename\*\s*=\s*([^;]+)/i)
  if (filenameStarMatch?.[1]) {
    const raw = stripQuotes(filenameStarMatch[1])
    const decoded = decodeRFC5987Value(raw)
    if (decoded) return sanitizeFileName(decoded)
  }

  const filenameMatch = header.match(/filename\s*=\s*([^;]+)/i)
  if (filenameMatch?.[1]) {
    const raw = stripQuotes(filenameMatch[1])
    if (raw) return sanitizeFileName(raw)
  }

  return fallback
}

export function triggerBrowserDownload(blob: Blob, fileName: string): void {
  const url = window.URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = sanitizeFileName(fileName)
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  window.URL.revokeObjectURL(url)
}

export async function downloadPdfDocument(endpoint: string, fallbackFileName: string): Promise<void> {
  const response = await api.get(endpoint, {
    responseType: 'blob',
    headers: {
      Accept: 'application/pdf',
    },
  })

  const fileName = extractFileNameFromContentDisposition(
    response.headers['content-disposition'],
    fallbackFileName,
  )

  triggerBrowserDownload(response.data as Blob, fileName)
}
