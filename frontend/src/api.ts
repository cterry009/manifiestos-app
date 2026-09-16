import type {
  DuplicateInfo,
  Manifiesto,
  ManifiestoEditable,
  ManifiestoFilters,
  ReportResponse,
  SoatAlerta,
} from './types'

export class DuplicateManifiestoError extends Error {
  existingId: number
  fechaExpedicion: string | null
  empresa: string | null
  nuevosCampos: ManifiestoEditable

  constructor(detail: DuplicateInfo) {
    super(detail.message)
    this.existingId = detail.existing_id
    this.fechaExpedicion = detail.fecha_expedicion
    this.empresa = detail.empresa
    this.nuevosCampos = detail.nuevos_campos
  }
}

function buildQuery(filters?: ManifiestoFilters): string {
  if (!filters) return ''
  const params = new URLSearchParams()
  if (filters.desde) params.set('desde', filters.desde)
  if (filters.hasta) params.set('hasta', filters.hasta)
  if (filters.placa) params.set('placa', filters.placa)
  if (filters.conductor) params.set('conductor', filters.conductor)
  const qs = params.toString()
  return qs ? `?${qs}` : ''
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    if (res.status === 401) {
      window.dispatchEvent(new Event('auth:unauthorized'))
    }
    const body = await res.json().catch(() => ({ detail: res.statusText }))
    if (res.status === 409 && body.detail && typeof body.detail === 'object') {
      throw new DuplicateManifiestoError(body.detail as DuplicateInfo)
    }
    const detail = typeof body.detail === 'string' ? body.detail : 'Error de red'
    throw new Error(detail)
  }
  return res.json()
}

export async function login(username: string, password: string): Promise<{ username: string }> {
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Usuario o contraseña incorrectos')
  }
  return res.json()
}

export async function logout(): Promise<void> {
  await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' })
}

export async function me(): Promise<{ username: string }> {
  const res = await fetch('/api/auth/me', { credentials: 'include' })
  return handle<{ username: string }>(res)
}

export async function uploadManifiesto(file: File, force = false): Promise<Manifiesto> {
  const formData = new FormData()
  formData.append('file', file)
  const res = await fetch(`/api/manifiestos/upload${force ? '?force=true' : ''}`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })
  return handle<Manifiesto>(res)
}

export async function listManifiestos(filters?: ManifiestoFilters): Promise<Manifiesto[]> {
  const res = await fetch(`/api/manifiestos${buildQuery(filters)}`, { credentials: 'include' })
  return handle<Manifiesto[]>(res)
}

export async function getReport(filters?: ManifiestoFilters): Promise<ReportResponse> {
  const res = await fetch(`/api/manifiestos/report${buildQuery(filters)}`, { credentials: 'include' })
  return handle<ReportResponse>(res)
}

export async function updateManifiesto(id: number, data: ManifiestoEditable): Promise<Manifiesto> {
  const res = await fetch(`/api/manifiestos/${id}`, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  return handle<Manifiesto>(res)
}

export async function deleteManifiesto(id: number): Promise<void> {
  const res = await fetch(`/api/manifiestos/${id}`, { method: 'DELETE', credentials: 'include' })
  await handle(res)
}

export function excelExportUrl(filters?: ManifiestoFilters): string {
  return `/api/manifiestos/export/excel${buildQuery(filters)}`
}

export async function getSoatAlertas(dias = 30): Promise<SoatAlerta[]> {
  const res = await fetch(`/api/manifiestos/alertas/soat?dias=${dias}`, { credentials: 'include' })
  return handle<SoatAlerta[]>(res)
}
