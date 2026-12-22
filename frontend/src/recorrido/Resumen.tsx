import { EJES } from '../api/tipos'
import { kg } from '../textos'
import type { Estado } from './estado'
import { camposActivos, cargaTotalKg, decimas } from './peso'
import type { Paso } from './validar'

const NOMBRE_PESO = { piloto: 'Piloto', acompanante: 'Acompañante', equipaje: 'Equipaje' } as const

function textoMoto(e: Estado): string | undefined {
  if (!e.marcaMoto) return undefined
  const partes = [e.marcaMoto.name, e.lineaMoto?.name, e.anio].filter(Boolean).join(' ')
  return e.version && e.version.name !== 'Estándar' ? `${partes} · ${e.version.name}` : partes
}

function textoCarga(e: Estado): string | undefined {
  const pesos = camposActivos(e).filter((c) => decimas(e.pesos[c]) !== null)
  if (!pesos.length) return undefined
  const detalle = pesos.map((c) => `${NOMBRE_PESO[c]} ${kg(decimas(e.pesos[c])! / 10)} kg`).join(', ')
  const maxima = e.version?.carga_maxima_kg
  return `${detalle}. Total ${kg(cargaTotalKg(e))}${maxima ? ` de ${kg(maxima)}` : ''} kg`
}

function filasResumen(e: Estado): { paso: Paso; etiqueta: string; valor?: string }[] {
  const llantas = EJES.map((eje) => {
    const s = e.llantas[eje]
    const valor = s.marca && [s.marca.name, s.linea?.name, s.referencia && `${s.referencia.medida} ${s.referencia.indice_carga}${s.referencia.indice_velocidad}`]
      .filter(Boolean)
      .join(' ')
    return { paso: 'llantas' as Paso, etiqueta: `Llanta ${eje}`, valor }
  })
  return [
    { paso: 'moto', etiqueta: 'Moto', valor: textoMoto(e) },
    ...llantas,
    { paso: 'uso', etiqueta: 'Uso', valor: e.uso?.name },
    { paso: 'peso', etiqueta: 'Carga', valor: textoCarga(e) },
  ]
}

export function Resumen({ estado, onCambiar }: { estado: Estado; onCambiar?: (paso: Paso) => void }) {
  return (
    <dl className="resumen">
      {filasResumen(estado).map((fila) => (
        <div className="resumen-fila" key={fila.etiqueta}>
          <dt>{fila.etiqueta}</dt>
          <dd>
            <span className={fila.valor ? undefined : 'pendiente'}>{fila.valor ?? 'Sin elegir'}</span>
            {onCambiar && (
              <button
                type="button"
                className="enlace"
                onClick={() => onCambiar(fila.paso)}
                aria-label={`Cambiar ${fila.etiqueta.toLowerCase()}`}
              >
                Cambiar
              </button>
            )}
          </dd>
        </div>
      ))}
    </dl>
  )
}
