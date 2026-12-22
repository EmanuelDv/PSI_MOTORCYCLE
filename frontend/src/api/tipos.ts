// Formas de la API de Django (docs/CONTEXTO.md, sección 8).

export type Eje = 'delantera' | 'trasera'
export const EJES: Eje[] = ['delantera', 'trasera']

export interface Opcion {
  id: number
  name: string
}

export interface Version extends Opcion {
  anio_desde: number
  anio_hasta: number
  medida_delantera: string
  medida_trasera: string
  carga_maxima_kg: string | null
}

export interface LineaLlanta extends Opcion {
  apta_tierra: boolean | null
}

export interface Referencia {
  id: number
  medida: string
  posicion: string
  construccion: string | null
  indice_carga: number
  indice_velocidad: string
  velocidad_kmh: number
  codigo_fabricante: string
  psi_maximo: string | null
}

export interface Uso {
  codigo: string
  name: string
  exige_apta_tierra: boolean
}

export interface PeticionCalculo {
  version_id: number
  referencia_delantera_id: number
  referencia_trasera_id: number
  uso: string
  piloto_kg: string
  acompanante_kg?: string
  equipaje_kg?: string
}

export interface ParPsi {
  delantera: number
  trasera: number
}

export interface ResultadoCalculo {
  tipo: 'ideal' | 'propuesto' | 'sin_psi'
  calle: ParPsi | null
  temporal: ParPsi | null
  carga_kg: string
  carga_maxima_kg: string | null
  exceso_kg: string
  avisos: string[]
  motivo: string | null
}
