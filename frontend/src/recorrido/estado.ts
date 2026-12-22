// Estado del recorrido. Vive en memoria: nada va a localStorage ni a la URL (CLAUDE.md, regla 6).
import type { Eje, LineaLlanta, Opcion, Referencia, Uso, Version } from '../api/tipos'

export interface SeleccionLlanta {
  marca?: Opcion
  linea?: LineaLlanta
  referencia?: Referencia
}

export type CampoPeso = 'piloto' | 'acompanante' | 'equipaje'
export type Interruptor = 'acompanante' | 'equipaje'

export interface Estado {
  marcaMoto?: Opcion
  lineaMoto?: Opcion
  anio?: number
  version?: Version
  llantas: Record<Eje, SeleccionLlanta>
  uso?: Uso
  pesos: Record<CampoPeso, string>
  lleva: Record<Interruptor, boolean>
}

export const ESTADO_INICIAL: Estado = {
  llantas: { delantera: {}, trasera: {} },
  pesos: { piloto: '', acompanante: '', equipaje: '' },
  lleva: { acompanante: false, equipaje: false },
}

export type Accion =
  | { tipo: 'marcaMoto'; valor?: Opcion }
  | { tipo: 'lineaMoto'; valor?: Opcion }
  | { tipo: 'anio'; valor?: number; version?: Version }
  | { tipo: 'version'; valor?: Version }
  | { tipo: 'marcaLlanta'; eje: Eje; valor?: Opcion }
  | { tipo: 'lineaLlanta'; eje: Eje; valor?: LineaLlanta }
  | { tipo: 'referencia'; eje: Eje; valor?: Referencia }
  | { tipo: 'copiarDelantera'; marca: Opcion; linea: LineaLlanta }
  | { tipo: 'uso'; valor: Uso }
  | { tipo: 'peso'; campo: CampoPeso; valor: string }
  | { tipo: 'interruptor'; campo: Interruptor; activo: boolean }
  | { tipo: 'reiniciar' }

const SIN_LLANTAS = ESTADO_INICIAL.llantas

/** Cambiar la moto borra las llantas: sus medidas dependen de la versión. */
function conVersion(estado: Estado, version: Version | undefined): Estado {
  if (estado.version?.id === version?.id) return estado
  return { ...estado, version, llantas: SIN_LLANTAS }
}

export function reducir(estado: Estado, accion: Accion): Estado {
  switch (accion.tipo) {
    case 'marcaMoto':
      if (estado.marcaMoto?.id === accion.valor?.id) return estado
      return conVersion({ ...estado, marcaMoto: accion.valor, lineaMoto: undefined, anio: undefined }, undefined)
    case 'lineaMoto':
      if (estado.lineaMoto?.id === accion.valor?.id) return estado
      return conVersion({ ...estado, lineaMoto: accion.valor, anio: undefined }, undefined)
    case 'anio':
      return conVersion({ ...estado, anio: accion.valor }, accion.version)
    case 'version':
      return conVersion(estado, accion.valor)
    case 'marcaLlanta': {
      // Cambiar la marca de una llanta borra su línea y su referencia, sin tocar la otra.
      if (estado.llantas[accion.eje].marca?.id === accion.valor?.id) return estado
      return { ...estado, llantas: { ...estado.llantas, [accion.eje]: { marca: accion.valor } } }
    }
    case 'lineaLlanta': {
      const actual = estado.llantas[accion.eje]
      if (actual.linea?.id === accion.valor?.id) return estado
      return { ...estado, llantas: { ...estado.llantas, [accion.eje]: { marca: actual.marca, linea: accion.valor } } }
    }
    case 'referencia':
      return {
        ...estado,
        llantas: { ...estado.llantas, [accion.eje]: { ...estado.llantas[accion.eje], referencia: accion.valor } },
      }
    case 'copiarDelantera':
      return { ...estado, llantas: { ...estado.llantas, trasera: { marca: accion.marca, linea: accion.linea } } }
    case 'uso':
      return { ...estado, uso: accion.valor }
    case 'peso':
      return { ...estado, pesos: { ...estado.pesos, [accion.campo]: accion.valor } }
    case 'interruptor':
      // Al apagar un interruptor, su peso se borra y no se envía.
      return {
        ...estado,
        lleva: { ...estado.lleva, [accion.campo]: accion.activo },
        pesos: accion.activo ? estado.pesos : { ...estado.pesos, [accion.campo]: '' },
      }
    case 'reiniciar':
      return ESTADO_INICIAL
  }
}
