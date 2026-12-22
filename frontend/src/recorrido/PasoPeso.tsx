import { kg, TEXTOS, textoAviso } from '../textos'
import { Aviso, CampoPeso, FormularioPaso, Interruptor } from './componentes'
import { cargaTotalKg } from './peso'
import type { PropsPaso } from './tipos'
import { erroresPeso } from './validar'

const UMBRAL_CARGA_ALTA = 0.9 // S9: el mismo umbral que usa la API para el aviso.

export function PasoPeso({ estado, despachar, onContinuar, onAtras }: PropsPaso) {
  const carga = cargaTotalKg(estado)
  const maxima = estado.version?.carga_maxima_kg ? Number(estado.version.carga_maxima_kg) : null
  const exceso = maxima !== null && carga > maxima ? Math.round((carga - maxima) * 10) / 10 : 0
  const alLimite = maxima !== null && !exceso && carga >= maxima * UMBRAL_CARGA_ALTA

  return (
    <FormularioPaso
      numero={4}
      titulo="Peso"
      validar={() => erroresPeso(estado)}
      onContinuar={onContinuar}
      onAtras={onAtras}
      textoContinuar={exceso ? 'Ver PSI propuesto' : 'Ver mi PSI'}
    >
      {(errores) => (
        <>
          <CampoPeso
            id="peso-piloto"
            etiqueta="Tu peso"
            ayuda={TEXTOS.ayudaPeso}
            valor={estado.pesos.piloto}
            onCambio={(valor) => despachar({ tipo: 'peso', campo: 'piloto', valor })}
            error={errores['peso-piloto']}
          />
          <Interruptor
            id="lleva-acompanante"
            texto="Llevo acompañante"
            activo={estado.lleva.acompanante}
            onCambio={(activo) => despachar({ tipo: 'interruptor', campo: 'acompanante', activo })}
          />
          {estado.lleva.acompanante && (
            <CampoPeso
              id="peso-acompanante"
              etiqueta="Peso del acompañante"
              valor={estado.pesos.acompanante}
              onCambio={(valor) => despachar({ tipo: 'peso', campo: 'acompanante', valor })}
              error={errores['peso-acompanante']}
            />
          )}
          <Interruptor
            id="lleva-equipaje"
            texto="Llevo equipaje"
            activo={estado.lleva.equipaje}
            onCambio={(activo) => despachar({ tipo: 'interruptor', campo: 'equipaje', activo })}
          />
          {estado.lleva.equipaje && (
            <CampoPeso
              id="peso-equipaje"
              etiqueta="Peso del equipaje"
              valor={estado.pesos.equipaje}
              onCambio={(valor) => despachar({ tipo: 'peso', campo: 'equipaje', valor })}
              error={errores['peso-equipaje']}
            />
          )}
          <div className="carga-total" aria-live="polite">
            <span>Carga total</span>
            <strong>
              {kg(carga)}
              {maxima !== null ? ` de ${kg(maxima)}` : ''} kg
            </strong>
          </div>
          {exceso > 0 && <Aviso gravedad="critico">{textoAviso('sobrecarga', { exceso })}</Aviso>}
          {alLimite && <Aviso gravedad="atencion">{textoAviso('carga_al_limite', { carga, maxima })}</Aviso>}
        </>
      )}
    </FormularioPaso>
  )
}
