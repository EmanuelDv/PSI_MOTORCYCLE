import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ErrorApi } from '../api/cliente'
import type { ParPsi, PeticionCalculo, ResultadoCalculo } from '../api/tipos'
import type { Estado } from '../recorrido/estado'
import { Aviso } from '../recorrido/componentes'
import { pesoParaApi } from '../recorrido/peso'
import { Resumen } from '../recorrido/Resumen'
import type { Paso } from '../recorrido/validar'
import { gravedadAviso, ROTULO_TEMPORAL, TEXTOS, textoAviso } from '../textos'

function peticionDe(e: Estado): PeticionCalculo {
  return {
    version_id: e.version!.id,
    referencia_delantera_id: e.llantas.delantera.referencia!.id,
    referencia_trasera_id: e.llantas.trasera.referencia!.id,
    uso: e.uso!.codigo,
    piloto_kg: pesoParaApi(e.pesos.piloto),
    // Interruptor apagado: el campo no se envía («no lleva»).
    ...(e.lleva.acompanante ? { acompanante_kg: pesoParaApi(e.pesos.acompanante) } : {}),
    ...(e.lleva.equipaje ? { equipaje_kg: pesoParaApi(e.pesos.equipaje) } : {}),
  }
}

type Fallo = { tipo: 'conexion' } | { tipo: 'limite' } | { tipo: 'datos'; mensajes: string[] }

function ParDePresiones({ par, rotulo, nota, variante }: { par: ParPsi; rotulo?: string; nota?: string; variante: string }) {
  return (
    <section className={`par-psi par-psi--${variante}`} aria-label={rotulo ?? 'Presión'}>
      {rotulo && <h2>{rotulo}</h2>}
      <div className="psi-cajas">
        {(['delantera', 'trasera'] as const).map((eje) => (
          <p className="psi" key={eje}>
            <span className="psi-eje">{eje === 'delantera' ? 'Delantera' : 'Trasera'}</span>
            <strong className="psi-valor">{par[eje]}</strong>
            <span className="psi-unidad">PSI</span>
          </p>
        ))}
      </div>
      {nota && <p className="ayuda">{nota}</p>}
    </section>
  )
}

interface Props {
  estado: Estado
  onCambiar: (paso: Paso) => void
  onReiniciar: () => void
}

export function Resultado({ estado, onCambiar, onReiniciar }: Props) {
  const peticion = useMemo(() => peticionDe(estado), [estado])
  const firma = JSON.stringify(peticion)
  const [intento, setIntento] = useState(0)
  const [respuesta, setRespuesta] = useState<{ firma: string; intento: number; datos?: ResultadoCalculo; fallo?: Fallo }>()
  const titulo = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    let vigente = true
    api.calcular(peticion).then(
      (datos) => vigente && setRespuesta({ firma, intento, datos }),
      (error: unknown) => {
        if (!vigente) return
        let fallo: Fallo = { tipo: 'conexion' }
        if (error instanceof ErrorApi && error.estado === 429) fallo = { tipo: 'limite' }
        else if (error instanceof ErrorApi && error.estado === 400 && error.campos)
          fallo = { tipo: 'datos', mensajes: Object.values(error.campos).flat() }
        setRespuesta({ firma, intento, fallo })
      },
    )
    return () => {
      vigente = false
    }
  }, [firma, intento]) // eslint-disable-line react-hooks/exhaustive-deps

  const actual = respuesta?.firma === firma && respuesta.intento === intento ? respuesta : undefined
  const datos = actual?.datos
  const fallo = actual?.fallo
  const calculando = !actual

  useEffect(() => {
    titulo.current?.focus()
  }, [datos, fallo])

  const propuesto = datos?.tipo === 'propuesto'
  const encabezado = calculando
    ? TEXTOS.calculando
    : fallo
      ? 'No pudimos calcular tu PSI'
      : datos!.tipo === 'sin_psi'
        ? 'No podemos calcular tu PSI'
        : propuesto
          ? 'PSI propuesto'
          : 'Tu PSI ideal'
  const rotuloTemporal = ROTULO_TEMPORAL[estado.uso!.codigo] ?? 'Temporal'
  const datosAviso = datos && { carga: datos.carga_kg, maxima: datos.carga_maxima_kg, exceso: datos.exceso_kg }

  return (
    <div className="paso resultado" aria-busy={calculando}>
      <p className="paso-numero">Resultado</p>
      <h1 ref={titulo} tabIndex={-1}>
        {encabezado}
      </h1>

      {fallo && (
        <div className="bloque-fallo">
          <Aviso gravedad="critico" rol="alert">
            {fallo.tipo === 'limite'
              ? TEXTOS.demasiadasPeticiones
              : fallo.tipo === 'datos'
                ? `Revisa tus respuestas: ${fallo.mensajes.join(' ')}`
                : TEXTOS.errorConexionCalculo}
          </Aviso>
          <button type="button" className="boton boton--principal" onClick={() => setIntento((n) => n + 1)} disabled={calculando}>
            {TEXTOS.reintentar}
          </button>
        </div>
      )}

      {datos && (
        <>
          {/* Regla 3: la advertencia de sobrecarga va antes de los números y no se puede cerrar. */}
          {propuesto && (
            <Aviso gravedad="critico" rol="alert">
              {textoAviso('sobrecarga', datosAviso)}
            </Aviso>
          )}
          {datos.tipo === 'sin_psi' && datos.motivo && (
            <Aviso gravedad="critico" rol="alert">
              {textoAviso(datos.motivo)}
            </Aviso>
          )}
          {datos.calle && datos.temporal && (
            <>
              <ParDePresiones par={datos.temporal} rotulo={rotuloTemporal} variante="temporal" />
              <ParDePresiones par={datos.calle} rotulo="En calle" nota={TEXTOS.vuelveALaCalle} variante="ideal" />
            </>
          )}
          {datos.calle && !datos.temporal && <ParDePresiones par={datos.calle} variante={propuesto ? 'propuesto' : 'ideal'} />}
          <ul className="avisos">
            {datos.avisos
              .filter((codigo) => codigo !== 'sobrecarga')
              .map((codigo) => (
                <li key={codigo}>
                  <Aviso gravedad={gravedadAviso(codigo)}>{textoAviso(codigo, datosAviso)}</Aviso>
                </li>
              ))}
          </ul>
        </>
      )}

      <h2 className="resumen-titulo">Tus respuestas</h2>
      <Resumen estado={estado} onCambiar={onCambiar} />

      <div className="acciones">
        {propuesto ? (
          <>
            <button type="button" className="boton boton--secundario" onClick={onReiniciar}>
              Hacer otro cálculo
            </button>
            <button type="button" className="boton boton--principal" onClick={() => onCambiar('peso')}>
              Corregir el peso
            </button>
          </>
        ) : (
          <button type="button" className="boton boton--principal" onClick={onReiniciar}>
            Hacer otro cálculo
          </button>
        )}
      </div>
    </div>
  )
}
