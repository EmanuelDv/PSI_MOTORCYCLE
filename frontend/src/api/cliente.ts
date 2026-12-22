// Cliente de la API. React solo habla con Django, nunca con Supabase.
import type { Eje, LineaLlanta, Opcion, PeticionCalculo, Referencia, ResultadoCalculo, Uso, Version } from './tipos'

const BASE = (import.meta.env.VITE_API_URL ?? '/api').replace(/\/$/, '')

export class ErrorApi extends Error {
  readonly estado: number
  readonly campos: Record<string, string[]> | null

  constructor(estado: number, campos: Record<string, string[]> | null) {
    super(`La API respondió ${estado}`)
    this.estado = estado
    this.campos = campos
  }
}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  const respuesta = await fetch(`${BASE}${ruta}`, {
    ...init,
    headers: { Accept: 'application/json', ...(init?.body ? { 'Content-Type': 'application/json' } : {}) },
  })
  if (!respuesta.ok) {
    throw new ErrorApi(respuesta.status, await respuesta.json().catch(() => null))
  }
  return respuesta.json() as Promise<T>
}

const q = (params: Record<string, string | number>) => new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)]))

export const api = {
  marcasMotos: () => pedir<Opcion[]>('/motos/marcas/'),
  lineasMotos: (marca: number) => pedir<Opcion[]>(`/motos/lineas/?${q({ marca })}`),
  versiones: (linea: number) => pedir<Version[]>(`/motos/versiones/?${q({ linea })}`),
  marcasLlantas: (version: number, eje: Eje) => pedir<Opcion[]>(`/llantas/marcas/?${q({ version, eje })}`),
  lineasLlantas: (version: number, eje: Eje, marca: number) =>
    pedir<LineaLlanta[]>(`/llantas/lineas/?${q({ version, eje, marca })}`),
  referencias: (version: number, eje: Eje, linea: number) =>
    pedir<Referencia[]>(`/llantas/referencias/?${q({ version, eje, linea })}`),
  usos: () => pedir<Uso[]>('/usos/'),
  // Los pesos van solo en el cuerpo del POST: nunca en la URL.
  calcular: (peticion: PeticionCalculo) =>
    pedir<ResultadoCalculo>('/calculo-psi/', { method: 'POST', body: JSON.stringify(peticion) }),
}
