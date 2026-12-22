import type { Dispatch, ReactNode } from 'react'
import type { Accion, Estado } from './estado'

export interface PropsPaso {
  estado: Estado
  despachar: Dispatch<Accion>
  onContinuar: () => void
  onAtras?: () => void
  antes?: ReactNode
}
