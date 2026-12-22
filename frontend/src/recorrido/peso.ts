// Validación de pesos: docs/CONTEXTO.md, sección 9.2. Un decimal, con coma o punto.
import type { CampoPeso, Estado } from './estado'

export const REGLAS_PESO: Record<CampoPeso, { min: number; max: number; vacio: string }> = {
  piloto: { min: 30, max: 200, vacio: 'Escribe tu peso.' },
  acompanante: { min: 10, max: 200, vacio: 'Escribe el peso del acompañante o desactiva la opción.' },
  equipaje: { min: 1, max: 100, vacio: 'Escribe el peso del equipaje o desactiva la opción.' },
}

/** Devuelve el peso en décimas de kg (entero, para sumar sin errores de coma flotante) o null si no es válido. */
export function decimas(texto: string): number | null {
  const limpio = texto.trim().replace(',', '.')
  if (!/^\d{1,3}(\.\d)?$/.test(limpio)) return null
  return Math.round(Number(limpio) * 10)
}

export function errorPeso(campo: CampoPeso, texto: string): string | null {
  const { min, max, vacio } = REGLAS_PESO[campo]
  const limpio = texto.trim()
  if (!limpio) return vacio
  if (/[^\d.,]/.test(limpio)) return 'Escribe solo números.'
  if (/^\d+[.,]\d{2,}$/.test(limpio)) return 'Usa como máximo un decimal.'
  const valor = decimas(limpio)
  if (valor === null || valor < min * 10 || valor > max * 10) return `Escribe un peso entre ${min} y ${max} kg.`
  return null
}

/** Para enviar a la API: punto decimal. */
export function pesoParaApi(texto: string): string {
  return texto.trim().replace(',', '.')
}

export function camposActivos(estado: Estado): CampoPeso[] {
  return ['piloto', ...(['acompanante', 'equipaje'] as const).filter((c) => estado.lleva[c])]
}

/** Suma lo que ya se puede leer. Solo para el aviso del paso 4: React no repite la fórmula del PSI. */
export function cargaTotalKg(estado: Estado): number {
  return camposActivos(estado).reduce((suma, campo) => suma + (decimas(estado.pesos[campo]) ?? 0), 0) / 10
}
