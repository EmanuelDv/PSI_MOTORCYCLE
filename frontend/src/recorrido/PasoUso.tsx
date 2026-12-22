import { api } from '../api/cliente'
import { useLista } from '../api/useLista'
import { AYUDA_USO } from '../textos'
import { Aviso, ErrorCampo, ErrorDeCarga, FormularioPaso } from './componentes'
import type { PropsPaso } from './tipos'
import { erroresUso } from './validar'

export function PasoUso({ estado, despachar, onContinuar, onAtras }: PropsPaso) {
  const usos = useLista('usos', api.usos)
  const { delantera, trasera } = estado.llantas
  const llantaDeCalle = estado.uso?.exige_apta_tierra && !(delantera.linea?.apta_tierra && trasera.linea?.apta_tierra)

  return (
    <FormularioPaso numero={3} titulo="Uso" validar={() => erroresUso(estado)} onContinuar={onContinuar} onAtras={onAtras}>
      {(errores) => (
        <fieldset className="opciones" aria-describedby={errores.uso ? 'uso-error' : undefined}>
          <legend>¿Cómo usas tu moto?</legend>
          {usos.cargando && <p className="ayuda">Cargando…</p>}
          {usos.error && <ErrorDeCarga texto="No pudimos cargar los usos. Revisa tu conexión." onReintentar={usos.reintentar} />}
          {usos.datos?.map((uso, i) => (
            <label key={uso.codigo} className="opcion">
              <input
                id={i === 0 ? 'uso' : undefined}
                type="radio"
                name="uso"
                aria-labelledby={`uso-${uso.codigo}`}
                aria-describedby={AYUDA_USO[uso.codigo] ? `uso-${uso.codigo}-ayuda` : undefined}
                checked={estado.uso?.codigo === uso.codigo}
                onChange={() => despachar({ tipo: 'uso', valor: uso })}
              />
              <span>
                <strong id={`uso-${uso.codigo}`}>{uso.name}</strong>
                {AYUDA_USO[uso.codigo] && (
                  <span className="ayuda" id={`uso-${uso.codigo}-ayuda`}>
                    {AYUDA_USO[uso.codigo]}
                  </span>
                )}
              </span>
            </label>
          ))}
          <ErrorCampo id="uso" error={errores.uso} />
          {llantaDeCalle && (
            <Aviso gravedad="atencion">
              Una de tus llantas no está hecha para tierra. Te mostraremos la presión de calle.
            </Aviso>
          )}
        </fieldset>
      )}
    </FormularioPaso>
  )
}
