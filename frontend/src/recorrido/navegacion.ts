// Cada paso tiene su dirección (#/moto, #/llantas…) para que el botón «atrás» del navegador funcione.
// La dirección nunca lleva pesos ni elecciones.
import { useEffect, useState } from 'react'
import { PASOS, type Paso } from './validar'

function pasoDeLaDireccion(): Paso | null {
  const nombre = window.location.hash.replace(/^#\/?/, '')
  return PASOS.includes(nombre as Paso) ? (nombre as Paso) : null
}

export function usePasoEnDireccion() {
  const [paso, setPaso] = useState<Paso | null>(pasoDeLaDireccion)

  useEffect(() => {
    const alCambiar = () => setPaso(pasoDeLaDireccion())
    window.addEventListener('hashchange', alCambiar)
    return () => window.removeEventListener('hashchange', alCambiar)
  }, [])

  const ir = (destino: Paso, reemplazar = false) => {
    const url = `#/${destino}`
    if (reemplazar) window.history.replaceState(null, '', url)
    else window.history.pushState(null, '', url)
    setPaso(destino)
  }

  return { paso, ir }
}
