import { useEffect, useState } from 'react'

// Las listas del catálogo se guardan en memoria mientras dura la visita, para que «Atrás» no las vuelva a pedir.
const cache = new Map<string, Promise<unknown>>()

export function cargarConCache<T>(clave: string, cargar: () => Promise<T>): Promise<T> {
  let promesa = cache.get(clave) as Promise<T> | undefined
  if (!promesa) {
    promesa = cargar()
    cache.set(clave, promesa)
    promesa.catch(() => cache.delete(clave))
  }
  return promesa
}

interface EstadoLista<T> {
  clave: string | null
  datos?: T[]
  error?: boolean
}

/** Carga una lista cuando `clave` no es null. Cambiar la clave vuelve a cargar. */
export function useLista<T>(clave: string | null, cargar: () => Promise<T[]>) {
  const [estado, setEstado] = useState<EstadoLista<T>>({ clave: null })
  const [intento, setIntento] = useState(0)

  useEffect(() => {
    if (clave === null) return
    let vigente = true
    cargarConCache(clave, cargar).then(
      (datos) => vigente && setEstado({ clave, datos }),
      () => vigente && setEstado({ clave, error: true }),
    )
    return () => {
      vigente = false
    }
    // `cargar` cambia en cada render; la clave ya identifica la consulta.
  }, [clave, intento]) // eslint-disable-line react-hooks/exhaustive-deps

  const actual = estado.clave === clave ? estado : { clave }
  return {
    datos: clave === null ? undefined : actual.datos,
    cargando: clave !== null && !actual.datos && !actual.error,
    error: clave !== null && Boolean(actual.error),
    reintentar: () => {
      setEstado({ clave })
      setIntento((n) => n + 1)
    },
  }
}
