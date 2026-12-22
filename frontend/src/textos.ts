// Textos de avisos y motivos: docs/CONTEXTO.md, sección 9.3. La API devuelve códigos; aquí van las palabras.

const numero = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 1 })

/** "20.0" → "20", "72.5" → "72,5". */
export function kg(valor: string | number): string {
  return numero.format(typeof valor === 'number' ? valor : Number(valor))
}

export interface DatosAviso {
  carga?: string | number
  maxima?: string | number | null
  exceso?: string | number
}

export type Gravedad = 'critico' | 'atencion' | 'info'

export const AVISOS: Record<string, { gravedad: Gravedad; texto: (d: DatosAviso) => string }> = {
  medir_en_frio: {
    gravedad: 'info',
    texto: () => 'Mide con las llantas frías: antes de rodar o tras 3 horas quieta. En caliente la lectura sube; no saques aire.',
  },
  confirmar_con_manual: {
    gravedad: 'info',
    texto: () => 'Confirma este valor con el manual o la etiqueta de tu moto.',
  },
  sobrecarga: {
    gravedad: 'critico',
    texto: (d) =>
      `Superas la carga máxima en ${kg(d.exceso ?? 0)} kg. Este PSI es solo una propuesta y no hace segura la sobrecarga. Reduce la carga antes de salir.`,
  },
  carga_al_limite: {
    gravedad: 'atencion',
    texto: (d) =>
      `Llevas ${kg(d.carga ?? 0)} de ${kg(d.maxima ?? 0)} kg. Cuenta también casco, ropa y accesorios: podrías superar el máximo.`,
  },
  sin_limite_de_carga: {
    gravedad: 'atencion',
    texto: () => 'No tenemos el límite de carga de esta moto. Compruébalo en el manual antes de salir.',
  },
  equipaje_excedido: {
    gravedad: 'atencion',
    texto: () => 'Tu equipaje supera el límite de la parrilla. Reduce el peso antes de salir.',
  },
  llanta_distinta_de_fabrica: {
    gravedad: 'atencion',
    texto: () =>
      'Una de tus llantas tiene un índice de velocidad o una construcción distinta a la original. Confírmala con el fabricante o tu taller.',
  },
  llantas_distintas_entre_si: {
    gravedad: 'atencion',
    texto: () =>
      'Tus llantas delantera y trasera no son de la misma marca y línea. Confirma con el fabricante o tu taller que pueden usarse juntas.',
  },
  uso_sin_ajuste_por_carga: {
    gravedad: 'atencion',
    texto: () => 'Con esta carga te mostramos la presión de calle.',
  },
  uso_sin_ajuste_por_llanta: {
    gravedad: 'atencion',
    texto: () => 'Una de tus llantas no está hecha para tierra. Te mostramos la presión de calle.',
  },
  revisar_flanco: {
    gravedad: 'info',
    texto: () => 'Revisa en el costado de la llanta que esta presión no supere el máximo indicado.',
  },
  sin_presion_fabrica: {
    gravedad: 'critico',
    texto: () => 'No tenemos la presión de fábrica de esta moto. Sin ese dato no calculamos el PSI. Usa el del manual o la etiqueta.',
  },
  llanta_incompatible: {
    gravedad: 'critico',
    texto: () => 'Esta llanta no corresponde a la medida o la carga que pide tu moto. Elige otra referencia.',
  },
  supera_maximo_de_llanta: {
    gravedad: 'critico',
    texto: () => 'Esta llanta no admite la presión que pide tu moto. Consulta el manual o a tu taller.',
  },
}

export function textoAviso(codigo: string, datos: DatosAviso = {}): string {
  return AVISOS[codigo]?.texto(datos) ?? 'Revisa los datos de tu moto y tus llantas con tu taller.'
}

export function gravedadAviso(codigo: string): Gravedad {
  return AVISOS[codigo]?.gravedad ?? 'atencion'
}

export const ETIQUETA_GRAVEDAD: Record<Gravedad, string> = {
  critico: 'Advertencia',
  atencion: 'Atención',
  info: 'Recuerda',
}

export const TEXTOS = {
  errorConexionCalculo: 'No pudimos calcular tu PSI. Tus respuestas siguen aquí. Revisa tu conexión e inténtalo de nuevo.',
  demasiadasPeticiones: 'Hiciste muchos cálculos seguidos. Espera un minuto e inténtalo de nuevo.',
  reintentar: 'Reintentar',
  empecemos: 'Empecemos por tu moto',
  ayudaPeso: 'Incluye casco y equipo',
  vuelveALaCalle: 'Vuelve a esta presión antes de salir a la vía',
  calculando: 'Calculando tu PSI…',
}

// Ayuda bajo cada uso. «Mixto» es urbano y deportivo, sin tierra (decisión 5).
export const AYUDA_USO: Record<string, string> = {
  urbano: 'Ciudad y trayectos del día a día.',
  deportivo: 'Manejo deportivo en vías públicas.',
  mixto: 'Urbano y deportivo. No incluye caminos de tierra.',
  offroad: 'Caminos de tierra o destapados.',
  circuito: 'Pista cerrada.',
}

// Rótulo de la presión temporal según el uso.
export const ROTULO_TEMPORAL: Record<string, string> = {
  offroad: 'En tierra',
  circuito: 'En pista',
}
