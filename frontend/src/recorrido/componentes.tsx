import { useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { ETIQUETA_GRAVEDAD, TEXTOS, type Gravedad } from '../textos'
import type { Errores } from './validar'

// ---------- Avisos: color, ícono y rótulo, para no depender solo del color ----------

const ICONOS: Record<Gravedad, ReactNode> = {
  critico: <path d="M12 3 2 21h20L12 3Zm0 6v6m0 3v.01" />,
  atencion: <path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 5v5m0 3v.01" />,
  info: <path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 8v5m0-8v.01" />,
}

export function Aviso({ gravedad, children, rol }: { gravedad: Gravedad; children: ReactNode; rol?: 'alert' | 'status' }) {
  return (
    <div className={`aviso aviso--${gravedad}`} role={rol}>
      <svg className="aviso-icono" viewBox="0 0 24 24" aria-hidden="true">
        {ICONOS[gravedad]}
      </svg>
      <p>
        <strong>{ETIQUETA_GRAVEDAD[gravedad]}: </strong>
        {children}
      </p>
    </div>
  )
}

export function ErrorCampo({ id, error }: { id: string; error?: string }) {
  if (!error) return null
  return (
    <p className="error" id={`${id}-error`}>
      {error}
    </p>
  )
}

export function ErrorDeCarga({ texto, onReintentar }: { texto: string; onReintentar: () => void }) {
  return (
    <div className="error-carga" role="alert">
      <p>{texto}</p>
      <button type="button" className="boton boton--secundario" onClick={onReintentar}>
        {TEXTOS.reintentar}
      </button>
    </div>
  )
}

// ---------- Lista con buscador ----------

export interface EstadoCarga<T> {
  datos?: T[]
  cargando: boolean
  error: boolean
  reintentar: () => void
}

interface ListaProps<T> {
  id: string
  etiqueta: string
  carga: EstadoCarga<T>
  valor?: T
  idDe: (opcion: T) => number
  textoDe: (opcion: T) => string
  onCambio: (opcion: T | undefined) => void
  marcador: string
  /** Si falta un paso anterior: «Primero elige la marca». */
  bloqueado?: string
  error?: string
  textoErrorCarga: string
  textoVacio: string
  textoSinResultados: string
}

const LIMITE_SIN_BUSCADOR = 8
const normalizar = (texto: string) =>
  texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim()

export function Lista<T>(props: ListaProps<T>) {
  const { id, etiqueta, carga, valor, idDe, textoDe, onCambio, marcador, bloqueado, error } = props
  const [busqueda, setBusqueda] = useState('')
  const opciones = carga.datos ?? []
  const conBuscador = !bloqueado && opciones.length > LIMITE_SIN_BUSCADOR
  const filtro = normalizar(busqueda)
  const visibles = opciones.filter(
    (o) => !filtro || normalizar(textoDe(o)).includes(filtro) || (valor !== undefined && idDe(o) === idDe(valor)),
  )
  const sinResultados = conBuscador && filtro !== '' && !visibles.some((o) => normalizar(textoDe(o)).includes(filtro))
  const vacio = !bloqueado && carga.datos !== undefined && opciones.length === 0
  const deshabilitada = Boolean(bloqueado) || carga.cargando || carga.error || vacio
  const descripciones = [error && `${id}-error`, sinResultados && `${id}-sin`].filter(Boolean).join(' ') || undefined

  return (
    <div className="campo">
      <label htmlFor={id}>{etiqueta}</label>
      {conBuscador && (
        <input
          type="search"
          className="buscador"
          aria-label={`Buscar en ${etiqueta.toLowerCase()}`}
          placeholder="Buscar…"
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
        />
      )}
      <select
        id={id}
        value={valor === undefined ? '' : String(idDe(valor))}
        disabled={deshabilitada}
        aria-invalid={Boolean(error)}
        aria-describedby={descripciones}
        onChange={(e) => onCambio(opciones.find((o) => String(idDe(o)) === e.target.value))}
      >
        <option value="">{bloqueado ?? (carga.cargando ? 'Cargando…' : marcador)}</option>
        {!bloqueado &&
          visibles.map((o) => (
            <option key={idDe(o)} value={idDe(o)}>
              {textoDe(o)}
            </option>
          ))}
      </select>
      {sinResultados && (
        <p className="ayuda" id={`${id}-sin`}>
          {props.textoSinResultados}
        </p>
      )}
      {!bloqueado && carga.error && <ErrorDeCarga texto={props.textoErrorCarga} onReintentar={carga.reintentar} />}
      {vacio && <p className="ayuda">{props.textoVacio}</p>}
      <ErrorCampo id={id} error={error} />
    </div>
  )
}

// ---------- Interruptor y campo de peso ----------

export function Interruptor(props: { id: string; texto: string; activo: boolean; onCambio: (activo: boolean) => void }) {
  return (
    <label className="interruptor" htmlFor={props.id}>
      <input
        id={props.id}
        type="checkbox"
        role="switch"
        checked={props.activo}
        onChange={(e) => props.onCambio(e.target.checked)}
      />
      <span className="interruptor-pista" aria-hidden="true" />
      <span>{props.texto}</span>
    </label>
  )
}

export function CampoPeso(props: {
  id: string
  etiqueta: string
  valor: string
  onCambio: (valor: string) => void
  error?: string
  ayuda?: string
}) {
  const ayudaId = props.ayuda ? `${props.id}-ayuda` : undefined
  const descripciones = [ayudaId, props.error && `${props.id}-error`].filter(Boolean).join(' ') || undefined
  return (
    <div className="campo">
      <label htmlFor={props.id}>{props.etiqueta}</label>
      {props.ayuda && (
        <p className="ayuda" id={ayudaId}>
          {props.ayuda}
        </p>
      )}
      <div className="con-unidad">
        <input
          id={props.id}
          type="text"
          inputMode="decimal"
          autoComplete="off"
          enterKeyHint="next"
          value={props.valor}
          aria-invalid={Boolean(props.error)}
          aria-describedby={descripciones}
          onChange={(e) => props.onCambio(e.target.value)}
        />
        <span aria-hidden="true">kg</span>
      </div>
      <ErrorCampo id={props.id} error={props.error} />
    </div>
  )
}

// ---------- Formulario de un paso ----------

interface FormularioPasoProps {
  numero: number
  titulo: string
  validar: () => Errores
  onContinuar: () => void
  onAtras?: () => void
  textoContinuar?: string
  /** Contenido que va antes del título, como «Empecemos por tu moto». */
  antes?: ReactNode
  children: (errores: Errores) => ReactNode
}

/** «Continuar» siempre se puede tocar: si falta algo, marca el campo y lleva el foco a él. */
export function FormularioPaso(props: FormularioPasoProps) {
  const [intentado, setIntentado] = useState(false)
  const titulo = useRef<HTMLHeadingElement>(null)
  const tituloId = useId()
  const errores = intentado ? props.validar() : {}

  useEffect(() => {
    titulo.current?.focus()
  }, [])

  const enviar = (evento: FormEvent) => {
    evento.preventDefault()
    const encontrados = props.validar()
    const primero = Object.keys(encontrados)[0]
    if (!primero) {
      props.onContinuar()
      return
    }
    setIntentado(true)
    requestAnimationFrame(() => document.getElementById(primero)?.focus())
  }

  return (
    <form className="paso" noValidate onSubmit={enviar} aria-labelledby={tituloId}>
      {props.antes}
      <p className="paso-numero">Paso {props.numero} de 4</p>
      <h1 id={tituloId} ref={titulo} tabIndex={-1}>
        {props.titulo}
      </h1>
      {props.children(errores)}
      <div className="acciones">
        {props.onAtras && (
          <button type="button" className="boton boton--secundario" onClick={props.onAtras}>
            Atrás
          </button>
        )}
        <button type="submit" className="boton boton--principal">
          {props.textoContinuar ?? 'Continuar'}
        </button>
      </div>
    </form>
  )
}
