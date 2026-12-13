import { useEffect, useState } from 'react'

export type News = {
  id: number
  title: string
  category: string
  summary: string
  content: string | null
  published_at: string
  is_published: boolean
}

export type Photo = {
  id: number
  type: 'photo' | 'video'
  title: string
  date: string
  image: string
  alt: string
  description: string
}

export type SiteLink = { id: number; title: string; url: string }
export type ContactsContent = { text: string; links: SiteLink[] }

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export async function siteApi<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  if (path.startsWith('/admin/') && options.method) headers.set('X-Admin-Request', '1')
  const response = await fetch('/api/v1' + path, { ...options, headers, credentials: 'same-origin' })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = typeof body?.detail === 'string'
      ? body.detail
      : response.status === 422
        ? 'Проверьте заполнение полей и формат ссылки или файла.'
        : 'Сервер не смог выполнить запрос. Попробуйте ещё раз.'
    throw new ApiError(response.status, message)
  }
  if (response.status === 204) return undefined as T
  return response.json()
}

export function useSiteContent<T>(path: string, fallback: T) {
  const [data, setData] = useState(fallback)

  useEffect(() => {
    const controller = new AbortController()
    siteApi<T>(path, { signal: controller.signal }).then(setData).catch(() => {
      // The public pages also run in static demo mode.
    })
    return () => controller.abort()
  }, [path])

  return data
}

export function formatNewsDate(date: string) {
  return new Intl.DateTimeFormat('ru-RU', { dateStyle: 'long', timeZone: 'UTC' }).format(new Date((/(?:Z|[+-]\d{2}:\d{2})$/i.test(date) ? date : date + 'Z')))
}
