// Qué falta en cada paso. Cada error se muestra debajo de su campo.
import { EJES } from '../api/tipos'
import type { Estado } from './estado'
import { camposActivos, errorPeso } from './peso'

export type Paso = 'moto' | 'llantas' | 'uso' | 'peso' | 'resultado'
export const PASOS: Paso[] = ['moto', 'llantas', 'uso', 'peso', 'resultado']
export type Errores = Record<string, string>

export function erroresMoto(e: Estado): Errores {
  if (!e.marcaMoto) return { 'moto-marca': 'Elige la marca de tu moto.' }
  if (!e.lineaMoto) return { 'moto-linea': 'Elige la línea de tu moto.' }
  if (!e.anio) return { 'moto-anio': 'Elige el año de tu moto.' }
  if (!e.version) return { 'moto-version': 'Elige cuál es tu versión.' }
  return {}
}

export function erroresLlantas(e: Estado): Errores {
  const errores: Errores = {}
  for (const eje of EJES) {
    const s = e.llantas[eje]
    if (!s.marca) errores[`${eje}-marca`] = `Elige la marca de la llanta ${eje}.`
    else if (!s.linea) errores[`${eje}-linea`] = `Elige la línea de la llanta ${eje}.`
    else if (!s.referencia) errores[`${eje}-referencia`] = `Elige la referencia de la llanta ${eje}.`
  }
  return errores
}

export function erroresUso(e: Estado): Errores {
  return e.uso ? {} : { uso: 'Elige cómo usas tu moto.' }
}

export function erroresPeso(e: Estado): Errores {
  const errores: Errores = {}
  for (const campo of camposActivos(e)) {
    const error = errorPeso(campo, e.pesos[campo])
    if (error) errores[`peso-${campo}`] = error
  }
  return errores
}

const VALIDAR: Record<Exclude<Paso, 'resultado'>, (e: Estado) => Errores> = {
  moto: erroresMoto,
  llantas: erroresLlantas,
  uso: erroresUso,
  peso: erroresPeso,
}

export function erroresDe(paso: Paso, e: Estado): Errores {
  return paso === 'resultado' ? {} : VALIDAR[paso](e)
}

/** Primer paso con datos pendientes; 'resultado' si todo está completo. */
export function primerPasoPendiente(e: Estado): Paso {
  return PASOS.find((p) => p !== 'resultado' && Object.keys(erroresDe(p, e)).length > 0) ?? 'resultado'
}

export function puedeAbrir(paso: Paso, e: Estado): boolean {
  return PASOS.indexOf(paso) <= PASOS.indexOf(primerPasoPendiente(e))
}
