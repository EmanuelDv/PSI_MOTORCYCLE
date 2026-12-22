import { useEffect, useReducer, useState } from 'react'
import { Aviso } from './recorrido/componentes'
import { ESTADO_INICIAL, reducir } from './recorrido/estado'
import { usePasoEnDireccion } from './recorrido/navegacion'
import { PasoLlantas } from './recorrido/PasoLlantas'
import { PasoMoto } from './recorrido/PasoMoto'
import { PasoPeso } from './recorrido/PasoPeso'
import { PasoUso } from './recorrido/PasoUso'
import { Resumen } from './recorrido/Resumen'
import { PASOS, primerPasoPendiente, puedeAbrir, type Paso } from './recorrido/validar'
import { Resultado } from './resultado/Resultado'
import { TEXTOS } from './textos'

const NOMBRES: Record<Exclude<Paso, 'resultado'>, string> = {
  moto: 'Tu moto',
  llantas: 'Tus llantas',
  uso: 'Uso',
  peso: 'Peso',
}

export default function App() {
  const [estado, despachar] = useReducer(reducir, ESTADO_INICIAL)
  const { paso, ir } = usePasoEnDireccion()
  const [empecemos, setEmpecemos] = useState(false)
  // Al tocar «Cambiar» en el resultado, «Continuar» vuelve directo al resultado si ya no falta nada.
  const [volverAlResultado, setVolverAlResultado] = useState(false)

  const pendiente = primerPasoPendiente(estado)
  const visible: Paso = paso && puedeAbrir(paso, estado) ? paso : pendiente

  // Una dirección a la que todavía no se puede llegar (p. ej. un enlace al resultado sin datos) lleva al primer paso pendiente.
  useEffect(() => {
    if (paso === visible) return
    // Sincroniza con la dirección del navegador, que es externa a React.
    // oxlint-disable-next-line react/set-state-in-effect
    if (paso !== null && visible === 'moto') setEmpecemos(true)
    ir(visible, true)
  }, [paso, visible]) // eslint-disable-line react-hooks/exhaustive-deps

  const continuarDesde = (actual: Paso) => () => {
    setEmpecemos(false)
    const siguiente = PASOS[PASOS.indexOf(actual) + 1]
    if (volverAlResultado && pendiente === 'resultado') {
      setVolverAlResultado(false)
      ir('resultado')
    } else ir(siguiente)
  }
  const atrasDesde = (actual: Paso) => () => ir(PASOS[PASOS.indexOf(actual) - 1])

  const cambiar = (destino: Paso) => {
    setVolverAlResultado(true)
    ir(destino)
  }
  const reiniciar = () => {
    despachar({ tipo: 'reiniciar' })
    setVolverAlResultado(false)
    setEmpecemos(false)
    ir('moto')
  }

  const comunes = { estado, despachar }
  const indice = PASOS.indexOf(visible)

  return (
    <div className="app">
      <header className="cabecera">
        <div className="cabecera-interior">
          <p className="logo">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="12" r="9" />
              <circle cx="12" cy="12" r="4" />
            </svg>
            PSI para tu moto
          </p>
          <ol className="progreso" aria-label="Progreso">
            {(Object.keys(NOMBRES) as (keyof typeof NOMBRES)[]).map((p, i) => (
              <li
                key={p}
                className={i < indice ? 'hecho' : i === indice ? 'actual' : undefined}
                aria-current={i === indice ? 'step' : undefined}
              >
                {NOMBRES[p]}
              </li>
            ))}
          </ol>
        </div>
      </header>

      <div className="contenido">
        <main className="principal">
          {visible === 'moto' && (
            <PasoMoto
              {...comunes}
              onContinuar={continuarDesde('moto')}
              antes={empecemos && <Aviso gravedad="info" rol="status">{TEXTOS.empecemos}</Aviso>}
            />
          )}
          {visible === 'llantas' && <PasoLlantas {...comunes} onContinuar={continuarDesde('llantas')} onAtras={atrasDesde('llantas')} />}
          {visible === 'uso' && <PasoUso {...comunes} onContinuar={continuarDesde('uso')} onAtras={atrasDesde('uso')} />}
          {visible === 'peso' && <PasoPeso {...comunes} onContinuar={continuarDesde('peso')} onAtras={atrasDesde('peso')} />}
          {visible === 'resultado' && <Resultado estado={estado} onCambiar={cambiar} onReiniciar={reiniciar} />}
        </main>

        <aside className="seleccion" aria-labelledby="titulo-seleccion">
          <h2 id="titulo-seleccion">Tu selección</h2>
          <Resumen estado={estado} />
        </aside>
      </div>
    </div>
  )
}
