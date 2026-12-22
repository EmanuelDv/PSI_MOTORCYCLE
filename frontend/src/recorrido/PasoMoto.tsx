import { useEffect } from 'react'
import { api } from '../api/cliente'
import type { Opcion, Version } from '../api/tipos'
import { useLista } from '../api/useLista'
import { ErrorCampo, FormularioPaso, Lista } from './componentes'
import type { PropsPaso } from './tipos'
import { erroresMoto } from './validar'

const ERROR_CARGA = 'No pudimos cargar las motos. Revisa tu conexión.'

function aniosDe(versiones: Version[] = []): Opcion[] {
  const anios = new Set<number>()
  for (const v of versiones) for (let a = v.anio_desde; a <= v.anio_hasta; a++) anios.add(a)
  return [...anios].sort((a, b) => b - a).map((a) => ({ id: a, name: String(a) }))
}

const delAnio = (versiones: Version[] = [], anio?: number) =>
  anio === undefined ? [] : versiones.filter((v) => v.anio_desde <= anio && anio <= v.anio_hasta)

export function PasoMoto({ estado, despachar, onContinuar, antes }: PropsPaso) {
  const { marcaMoto, lineaMoto, anio, version } = estado
  const marcas = useLista('motos/marcas', api.marcasMotos)
  const lineas = useLista(marcaMoto ? `motos/lineas/${marcaMoto.id}` : null, () => api.lineasMotos(marcaMoto!.id))
  const versiones = useLista(lineaMoto ? `motos/versiones/${lineaMoto.id}` : null, () => api.versiones(lineaMoto!.id))
  const anios = aniosDe(versiones.datos)
  const opcionesDelAnio = delAnio(versiones.datos, anio)

  const elegirAnio = (elegido?: number) => {
    const opciones = delAnio(versiones.datos, elegido)
    despachar({ tipo: 'anio', valor: elegido, version: opciones.length === 1 ? opciones[0] : undefined })
  }

  // Si la línea tiene un solo año, llega elegido.
  useEffect(() => {
    if (anios.length === 1 && anio === undefined) elegirAnio(anios[0].id)
  }, [versiones.datos]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <FormularioPaso numero={1} titulo="Tu moto" validar={() => erroresMoto(estado)} onContinuar={onContinuar} antes={antes}>
      {(errores) => (
        <>
          <Lista
            id="moto-marca"
            etiqueta="Marca"
            carga={marcas}
            valor={marcaMoto}
            idDe={(o) => o.id}
            textoDe={(o) => o.name}
            onCambio={(valor) => despachar({ tipo: 'marcaMoto', valor })}
            marcador="Elige una marca"
            error={errores['moto-marca']}
            textoErrorCarga={ERROR_CARGA}
            textoVacio="Aún no tenemos motos en el catálogo."
            textoSinResultados="No encontramos esa marca. Revisa cómo la escribiste."
          />
          <Lista
            id="moto-linea"
            etiqueta="Línea"
            carga={lineas}
            valor={lineaMoto}
            idDe={(o) => o.id}
            textoDe={(o) => o.name}
            onCambio={(valor) => despachar({ tipo: 'lineaMoto', valor })}
            marcador="Elige una línea"
            bloqueado={marcaMoto ? undefined : 'Primero elige la marca'}
            error={errores['moto-linea']}
            textoErrorCarga={ERROR_CARGA}
            textoVacio="Aún no tenemos motos de esta marca."
            textoSinResultados="No encontramos esa línea. Revisa cómo la escribiste."
          />
          <Lista
            id="moto-anio"
            etiqueta="Año del modelo"
            carga={{ ...versiones, datos: versiones.datos && anios }}
            valor={anio === undefined ? undefined : { id: anio, name: String(anio) }}
            idDe={(o) => o.id}
            textoDe={(o) => o.name}
            onCambio={(valor) => elegirAnio(valor?.id)}
            marcador="Elige el año"
            bloqueado={marcaMoto ? (lineaMoto ? undefined : 'Primero elige la línea') : 'Primero elige la marca'}
            error={errores['moto-anio']}
            textoErrorCarga={ERROR_CARGA}
            textoVacio="Aún no tenemos años de esta línea."
            textoSinResultados="No encontramos ese año."
          />
          {opcionesDelAnio.length > 1 && (
            <fieldset className="opciones" aria-describedby={errores['moto-version'] ? 'moto-version-error' : undefined}>
              <legend>¿Cuál es tu versión?</legend>
              {opcionesDelAnio.map((v, i) => (
                <label key={v.id} className="opcion">
                  <input
                    id={i === 0 ? 'moto-version' : undefined}
                    type="radio"
                    name="version"
                    aria-labelledby={`version-${v.id}`}
                    aria-describedby={`version-${v.id}-ayuda`}
                    checked={version?.id === v.id}
                    onChange={() => despachar({ tipo: 'version', valor: v })}
                  />
                  <span>
                    <strong id={`version-${v.id}`}>{v.name}</strong>
                    <span className="ayuda" id={`version-${v.id}-ayuda`}>
                      Llanta trasera {v.medida_trasera}
                    </span>
                  </span>
                </label>
              ))}
              <ErrorCampo id="moto-version" error={errores['moto-version']} />
            </fieldset>
          )}
        </>
      )}
    </FormularioPaso>
  )
}
