import { useEffect, useState } from 'react'
import { api } from '../api/cliente'
import { EJES, type Eje, type Referencia } from '../api/tipos'
import { cargarConCache, useLista } from '../api/useLista'
import { textoAviso } from '../textos'
import { Aviso, FormularioPaso, Lista } from './componentes'
import type { PropsPaso } from './tipos'
import { erroresLlantas, type Errores } from './validar'

const ERROR_CARGA = 'No pudimos cargar las llantas. Revisa tu conexión.'
const claveLineas = (version: number, eje: Eje, marca: number) => `llantas/lineas/${version}/${eje}/${marca}`

function textoReferencia(r: Referencia): string {
  return [`${r.medida} ${r.indice_carga}${r.indice_velocidad}`, r.codigo_fabricante].filter(Boolean).join(' · ')
}

function detalleReferencia(r: Referencia): string {
  return [
    `Índice de carga ${r.indice_carga}`,
    `velocidad ${r.indice_velocidad} (hasta ${r.velocidad_kmh} km/h)`,
    r.construccion ? `construcción ${r.construccion}` : 'construcción sin confirmar',
    r.psi_maximo ? `máximo ${r.psi_maximo.replace(/\.0$/, '')} PSI` : null,
  ]
    .filter(Boolean)
    .join(' · ')
}

function BloqueLlanta({ eje, estado, despachar, errores }: Pick<PropsPaso, 'estado' | 'despachar'> & { eje: Eje; errores: Errores }) {
  const version = estado.version!
  const { marca, linea, referencia } = estado.llantas[eje]
  const [avisoCopia, setAvisoCopia] = useState<string | null>(null)
  const marcas = useLista(`llantas/marcas/${version.id}/${eje}`, () => api.marcasLlantas(version.id, eje))
  const lineas = useLista(marca ? claveLineas(version.id, eje, marca.id) : null, () =>
    api.lineasLlantas(version.id, eje, marca!.id),
  )
  const referencias = useLista(linea ? `llantas/referencias/${version.id}/${eje}/${linea.id}` : null, () =>
    api.referencias(version.id, eje, linea!.id),
  )
  const delantera = estado.llantas.delantera

  // Si hay una sola referencia, llega elegida.
  useEffect(() => {
    if (referencias.datos?.length === 1 && !referencia) despachar({ tipo: 'referencia', eje, valor: referencias.datos[0] })
  }, [referencias.datos]) // eslint-disable-line react-hooks/exhaustive-deps

  const copiarDeLaDelantera = async () => {
    if (!delantera.marca || !delantera.linea) return
    const { marca: m, linea: l } = delantera
    setAvisoCopia(null)
    try {
      const lineasTraseras = await cargarConCache(claveLineas(version.id, 'trasera', m.id), () =>
        api.lineasLlantas(version.id, 'trasera', m.id),
      )
      const misma = lineasTraseras.find((x) => x.id === l.id)
      if (misma) despachar({ tipo: 'copiarDelantera', marca: m, linea: misma })
      else setAvisoCopia(`${m.name} ${l.name} no tiene llanta trasera en la medida de tu moto. Elige otra aquí.`)
    } catch {
      setAvisoCopia(ERROR_CARGA)
    }
  }

  const medida = eje === 'delantera' ? version.medida_delantera : version.medida_trasera
  const bloqueoLinea = marca ? undefined : 'Primero elige la marca'

  return (
    <section className="bloque-llanta" aria-labelledby={`titulo-${eje}`}>
      <h2 id={`titulo-${eje}`}>Llanta {eje}</h2>
      <p className="ayuda">Medida de tu moto: {medida}</p>
      {eje === 'trasera' && (
        <>
          <button
            type="button"
            className="boton boton--secundario boton--pequeno"
            onClick={copiarDeLaDelantera}
            disabled={!delantera.marca || !delantera.linea}
          >
            Copiar de la delantera
          </button>
          {avisoCopia && (
            <p className="ayuda" role="status">
              {avisoCopia}
            </p>
          )}
        </>
      )}
      <Lista
        id={`${eje}-marca`}
        etiqueta="Marca"
        carga={marcas}
        valor={marca}
        idDe={(o) => o.id}
        textoDe={(o) => o.name}
        onCambio={(valor) => despachar({ tipo: 'marcaLlanta', eje, valor })}
        marcador="Elige una marca"
        error={errores[`${eje}-marca`]}
        textoErrorCarga={ERROR_CARGA}
        textoVacio="Aún no tenemos llantas para la medida de tu moto."
        textoSinResultados="No encontramos esa marca. Revisa cómo la escribiste."
      />
      <Lista
        id={`${eje}-linea`}
        etiqueta="Línea"
        carga={lineas}
        valor={linea}
        idDe={(o) => o.id}
        textoDe={(o) => o.name}
        onCambio={(valor) => despachar({ tipo: 'lineaLlanta', eje, valor })}
        marcador="Elige una línea"
        bloqueado={bloqueoLinea}
        error={errores[`${eje}-linea`]}
        textoErrorCarga={ERROR_CARGA}
        textoVacio="Aún no tenemos llantas de esta marca."
        textoSinResultados="No encontramos esa línea. Revisa cómo la escribiste."
      />
      <Lista
        id={`${eje}-referencia`}
        etiqueta="Referencia"
        carga={referencias}
        valor={referencia}
        idDe={(o) => o.id}
        textoDe={textoReferencia}
        onCambio={(valor) => despachar({ tipo: 'referencia', eje, valor })}
        marcador="Elige una referencia"
        bloqueado={bloqueoLinea ?? (linea ? undefined : 'Primero elige la línea')}
        error={errores[`${eje}-referencia`]}
        textoErrorCarga={ERROR_CARGA}
        textoVacio="Aún no tenemos referencias de esta línea."
        textoSinResultados="No encontramos esa referencia."
      />
      {referencia && <p className="ayuda detalle-referencia">{detalleReferencia(referencia)}</p>}
    </section>
  )
}

export function PasoLlantas({ estado, despachar, onContinuar, onAtras }: PropsPaso) {
  const { delantera, trasera } = estado.llantas
  const distintas = delantera.linea && trasera.linea && delantera.linea.id !== trasera.linea.id
  return (
    <FormularioPaso numero={2} titulo="Tus llantas" validar={() => erroresLlantas(estado)} onContinuar={onContinuar} onAtras={onAtras}>
      {(errores) => (
        <>
          <div className="ejes">
            {EJES.map((eje) => (
              <BloqueLlanta key={eje} eje={eje} estado={estado} despachar={despachar} errores={errores} />
            ))}
          </div>
          {distintas && <Aviso gravedad="atencion">{textoAviso('llantas_distintas_entre_si')}</Aviso>}
        </>
      )}
    </FormularioPaso>
  )
}
