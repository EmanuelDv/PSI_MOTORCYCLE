import { expect, test, type Page } from '@playwright/test'

// Los tres ejemplos originales (docs/CONTEXTO.md, sección 3.3), con el catálogo de ejemplo de la NS400Z.
interface Ejemplo {
  nombre: string
  marcaLlanta: string
  lineaLlanta: string
  codigos?: [string, string] // si la línea tiene varias referencias
  uso: string
  piloto: string
  acompanante?: string
  equipaje?: string
  titulo: 'Tu PSI ideal' | 'PSI propuesto'
  avisos: string[]
}

const EJEMPLOS: Ejemplo[] = [
  {
    nombre: '1. Diablo Rosso IV, deportivo, 100 kg',
    marcaLlanta: 'Pirelli',
    lineaLlanta: 'Diablo Rosso IV',
    codigos: ['3978500', '3979100'],
    uso: 'Deportivo',
    piloto: '100',
    titulo: 'Tu PSI ideal',
    avisos: ['Mide con las llantas frías'],
  },
  {
    nombre: '2. Sportmax Q-Lite, urbano, 100 + 50 kg',
    marcaLlanta: 'Dunlop',
    lineaLlanta: 'Sportmax Q-Lite',
    uso: 'Urbano',
    piloto: '100',
    acompanante: '50',
    titulo: 'Tu PSI ideal',
    avisos: ['Llevas 150 de 150 kg', 'índice de velocidad o una construcción distinta'],
  },
  {
    nombre: '3. Road 6, mixto, 100 + 50 + 20 kg',
    marcaLlanta: 'Michelin',
    lineaLlanta: 'Road 6',
    uso: 'Mixto (urbano y deportivo)',
    piloto: '100',
    acompanante: '50',
    equipaje: '20',
    titulo: 'PSI propuesto',
    avisos: ['Superas la carga máxima en 20 kg'],
  },
]

async function valorDeOpcion(page: Page, select: string, texto: string): Promise<string> {
  const opcion = page.locator(`${select} option`, { hasText: texto })
  await expect(opcion).toHaveCount(1)
  return (await opcion.getAttribute('value'))!
}

async function comprobarResultado(page: Page, e: Ejemplo) {
  const titulo = page.getByRole('heading', { level: 1 })
  await expect(titulo).toHaveText(e.titulo)
  await expect(page.locator('.psi-valor')).toHaveText(['29', '32'])
  for (const aviso of e.avisos) await expect(page.locator('main')).toContainText(aviso)

  if (e.titulo === 'PSI propuesto') {
    // Reglas 2 y 3: nunca «PSI ideal» con sobrecarga, y la advertencia antes de los números.
    await expect(page.locator('main')).not.toContainText('PSI ideal')
    const alerta = page.getByRole('alert').filter({ hasText: 'Superas la carga máxima' })
    await expect(alerta).toBeVisible()
    const antes = await alerta.evaluate(
      (a) => !!(a.compareDocumentPosition(document.querySelector('.psi-valor')!) & Node.DOCUMENT_POSITION_FOLLOWING),
    )
    expect(antes).toBe(true)
    await expect(alerta.getByRole('button')).toHaveCount(0) // no se puede cerrar
  } else {
    await expect(page.locator('main')).not.toContainText('Superas la carga máxima')
  }
  // Los pesos nunca van en la URL.
  expect(page.url()).not.toMatch(/100|50|kg/)
}

for (const e of EJEMPLOS) {
  test(`con ratón o toque: ${e.nombre}`, async ({ page }) => {
    await page.goto('/')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Tu moto')

    await page.locator('#moto-marca').selectOption({ label: 'Bajaj' })
    await page.locator('#moto-linea').selectOption({ label: 'Pulsar NS400Z' })
    await page.locator('#moto-anio').selectOption({ label: '2026' })
    await page.getByRole('button', { name: 'Continuar' }).click()

    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Tus llantas')
    await page.locator('#delantera-marca').selectOption({ label: e.marcaLlanta })
    await page.locator('#delantera-linea').selectOption({ label: e.lineaLlanta })
    await page.getByRole('button', { name: 'Copiar de la delantera' }).click()
    await expect(page.locator('#trasera-linea')).toHaveValue(await page.locator('#delantera-linea').inputValue())
    if (e.codigos) {
      await page.locator('#delantera-referencia').selectOption(await valorDeOpcion(page, '#delantera-referencia', e.codigos[0]))
      await page.locator('#trasera-referencia').selectOption(await valorDeOpcion(page, '#trasera-referencia', e.codigos[1]))
    } else {
      // Una sola referencia por eje: llega elegida.
      await expect(page.locator('#delantera-referencia')).not.toHaveValue('')
      await expect(page.locator('#trasera-referencia')).not.toHaveValue('')
    }
    await page.getByRole('button', { name: 'Continuar' }).click()

    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Uso')
    await page.getByRole('radio', { name: e.uso, exact: true }).check()
    await page.getByRole('button', { name: 'Continuar' }).click()

    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Peso')
    await page.getByLabel('Tu peso').fill(e.piloto)
    if (e.acompanante) {
      await page.getByRole('switch', { name: 'Llevo acompañante' }).check({ force: true })
      await page.getByLabel('Peso del acompañante').fill(e.acompanante)
    }
    if (e.equipaje) {
      await page.getByRole('switch', { name: 'Llevo equipaje' }).check({ force: true })
      await page.getByLabel('Peso del equipaje').fill(e.equipaje)
    }
    const boton = e.titulo === 'PSI propuesto' ? 'Ver PSI propuesto' : 'Ver mi PSI'
    await page.getByRole('button', { name: boton }).click()

    await comprobarResultado(page, e)
  })
}

// ---------- Solo con teclado ----------

async function tabHasta(page: Page, selector: string) {
  const destino = page.locator(selector)
  await expect(destino).toBeEnabled()
  for (let i = 0; i < 25; i++) {
    if (await destino.evaluate((el) => el === document.activeElement)) return
    await page.keyboard.press('Tab')
  }
  throw new Error(`El tabulador no llegó a ${selector}`)
}

/** Elige una opción de una lista con las flechas, como lo haría una persona con el teclado. */
async function elegirConFlechas(page: Page, selector: string, texto: string) {
  await tabHasta(page, selector)
  const textos = await page.locator(`${selector} option`).allTextContents()
  const destino = textos.findIndex((t) => t.includes(texto))
  expect(destino).toBeGreaterThan(0)
  const actual = await page.locator(selector).evaluate((s: HTMLSelectElement) => s.selectedIndex)
  const tecla = destino > actual ? 'ArrowDown' : 'ArrowUp'
  for (let i = 0; i < Math.abs(destino - actual); i++) await page.keyboard.press(tecla)
  await expect(page.locator(`${selector} option:checked`)).toContainText(texto)
}

for (const e of EJEMPLOS) {
  test(`solo con teclado: ${e.nombre}`, async ({ page }) => {
    await page.goto('/')
    await expect(page.getByRole('heading', { level: 1 })).toBeFocused()

    await elegirConFlechas(page, '#moto-marca', 'Bajaj')
    await elegirConFlechas(page, '#moto-linea', 'Pulsar NS400Z')
    await elegirConFlechas(page, '#moto-anio', '2026')
    await page.keyboard.press('Tab')
    await expect(page.getByRole('button', { name: 'Continuar' })).toBeFocused()
    await page.keyboard.press('Enter')

    await expect(page.getByRole('heading', { level: 1, name: 'Tus llantas' })).toBeFocused()
    await elegirConFlechas(page, '#delantera-marca', e.marcaLlanta)
    await elegirConFlechas(page, '#delantera-linea', e.lineaLlanta)
    if (e.codigos) await elegirConFlechas(page, '#delantera-referencia', e.codigos[0])
    await tabHasta(page, 'button:has-text("Copiar de la delantera")')
    await page.keyboard.press('Enter')
    await expect(page.locator('#trasera-linea option:checked')).toHaveText(e.lineaLlanta)
    if (e.codigos) await elegirConFlechas(page, '#trasera-referencia', e.codigos[1])
    else await expect(page.locator('#trasera-referencia')).not.toHaveValue('')
    await tabHasta(page, 'button[type=submit]')
    await page.keyboard.press('Enter')

    await expect(page.getByRole('heading', { level: 1, name: 'Uso' })).toBeFocused()
    await tabHasta(page, '#uso')
    const usos = await page.locator('.opcion strong').allTextContents()
    const indice = usos.indexOf(e.uso)
    if (indice === 0) await page.keyboard.press('Space')
    for (let i = 0; i < indice; i++) await page.keyboard.press('ArrowDown')
    await expect(page.getByRole('radio', { name: e.uso, exact: true })).toBeChecked()
    await page.keyboard.press('Enter') // Enter continúa

    await expect(page.getByRole('heading', { level: 1, name: 'Peso' })).toBeFocused()
    await tabHasta(page, '#peso-piloto')
    await page.keyboard.type(e.piloto)
    if (e.acompanante) {
      await tabHasta(page, '#lleva-acompanante')
      await page.keyboard.press('Space')
      await tabHasta(page, '#peso-acompanante')
      await page.keyboard.type(e.acompanante)
    }
    if (e.equipaje) {
      await tabHasta(page, '#lleva-equipaje')
      await page.keyboard.press('Space')
      await tabHasta(page, '#peso-equipaje')
      await page.keyboard.type(e.equipaje)
    }
    await page.keyboard.press('Enter')

    await comprobarResultado(page, e)
  })
}

// ---------- Comportamientos del recorrido (sección 9.1 y 9.2) ----------

test('continuar sin datos marca el campo y lleva el foco a él', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Continuar' }).click()
  await expect(page.locator('#moto-marca')).toBeFocused()
  await expect(page.locator('#moto-marca')).toHaveAttribute('aria-invalid', 'true')
  await expect(page.getByText('Elige la marca de tu moto.')).toBeVisible()
})

test('un enlace al resultado sin datos lleva al paso 1', async ({ page }) => {
  await page.goto('/#/resultado')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Tu moto')
  await expect(page.getByText('Empecemos por tu moto')).toBeVisible()
  expect(page.url()).toMatch(/#\/moto$/)
})

test('validación de pesos, interruptor apagado y cambiar desde el resultado', async ({ page }) => {
  await page.goto('/')
  await page.locator('#moto-marca').selectOption({ label: 'Bajaj' })
  await page.locator('#moto-linea').selectOption({ label: 'Pulsar NS400Z' })
  await page.locator('#moto-anio').selectOption({ label: '2027' })
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.locator('#delantera-marca').selectOption({ label: 'Dunlop' })
  await page.locator('#delantera-linea').selectOption({ label: 'Sportmax Q-Lite' })
  await page.locator('#trasera-marca').selectOption({ label: 'Michelin' })
  await page.locator('#trasera-linea').selectOption({ label: 'Road 6' })
  await expect(page.getByText('no son de la misma marca y línea')).toBeVisible()
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.getByRole('radio', { name: 'Urbano', exact: true }).check()
  await page.getByRole('button', { name: 'Continuar' }).click()

  const piloto = page.getByLabel('Tu peso')
  await expect(piloto).toHaveAttribute('inputmode', 'decimal')
  await page.getByRole('button', { name: 'Ver mi PSI' }).click()
  await expect(page.getByText('Escribe tu peso.')).toBeVisible()
  await piloto.fill('250')
  await expect(page.getByText('Escribe un peso entre 30 y 200 kg.')).toBeVisible()
  await piloto.fill('8a')
  await expect(page.getByText('Escribe solo números.')).toBeVisible()
  await piloto.fill('72,5')
  await expect(page.locator('.carga-total')).toContainText('72,5 de 150 kg')

  const acompanante = page.getByRole('switch', { name: 'Llevo acompañante' })
  await acompanante.check({ force: true })
  await page.getByRole('button', { name: 'Ver mi PSI' }).click()
  await expect(page.getByText('Escribe el peso del acompañante o desactiva la opción.')).toBeVisible()
  await page.getByLabel('Peso del acompañante').fill('90')
  await expect(page.getByRole('button', { name: 'Ver PSI propuesto' })).toBeVisible()
  await acompanante.uncheck({ force: true }) // apagar borra el peso
  await acompanante.check({ force: true })
  await expect(page.getByLabel('Peso del acompañante')).toHaveValue('')
  await acompanante.uncheck({ force: true })
  await page.getByRole('button', { name: 'Ver mi PSI' }).click()

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Tu PSI ideal')
  await expect(page.locator('main')).toContainText('no son de la misma marca y línea')
  await page.getByRole('button', { name: 'Cambiar uso' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Uso')
  await page.getByRole('radio', { name: 'Deportivo', exact: true }).check()
  await page.getByRole('button', { name: 'Continuar' }).click()
  // Vuelve directo al resultado y recalcula.
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Tu PSI ideal')
  await expect(page.locator('main .resumen-fila', { hasText: 'Uso' })).toContainText('Deportivo')
  await expect(page.locator('.psi-valor')).toHaveText(['29', '32'])
})

test('offroad y circuito están inactivos hasta que un técnico los valide', async ({ page }) => {
  await page.goto('/')
  await page.locator('#moto-marca').selectOption({ label: 'Bajaj' })
  await page.locator('#moto-linea').selectOption({ label: 'Pulsar NS400Z' })
  await page.locator('#moto-anio').selectOption({ label: '2026' })
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.locator('#delantera-marca').selectOption({ label: 'Michelin' })
  await page.locator('#delantera-linea').selectOption({ label: 'Road 6' })
  await page.getByRole('button', { name: 'Copiar de la delantera' }).click()
  await expect(page.locator('#trasera-referencia')).not.toHaveValue('')
  await page.getByRole('button', { name: 'Continuar' }).click()
  await expect(page.getByRole('radio')).toHaveCount(3)
  await expect(page.getByRole('radio', { name: 'Circuito', exact: true })).toHaveCount(0)
})

test('con circuito validado se muestran «En pista» y «En calle» (API simulada)', async ({ page }) => {
  // Simula la API como quedará cuando el técnico valide circuito; la regla en sí se prueba en Django.
  await page.route('**/api/usos/', (ruta) =>
    ruta.fulfill({ json: [{ codigo: 'urbano', name: 'Urbano', exige_apta_tierra: false }, { codigo: 'circuito', name: 'Circuito', exige_apta_tierra: false }] }),
  )
  await page.route('**/api/calculo-psi/', (ruta) =>
    ruta.fulfill({
      json: {
        tipo: 'ideal', calle: { delantera: 29, trasera: 32 }, temporal: { delantera: 28, trasera: 31 },
        carga_kg: '80', carga_maxima_kg: '150.0', exceso_kg: '0',
        avisos: ['medir_en_frio', 'confirmar_con_manual', 'revisar_flanco'], motivo: null,
      },
    }),
  )
  await page.goto('/')
  await page.locator('#moto-marca').selectOption({ label: 'Bajaj' })
  await page.locator('#moto-linea').selectOption({ label: 'Pulsar NS400Z' })
  await page.locator('#moto-anio').selectOption({ label: '2026' })
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.locator('#delantera-marca').selectOption({ label: 'Michelin' })
  await page.locator('#delantera-linea').selectOption({ label: 'Road 6' })
  await page.getByRole('button', { name: 'Copiar de la delantera' }).click()
  await expect(page.locator('#trasera-referencia')).not.toHaveValue('')
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.getByRole('radio', { name: 'Circuito', exact: true }).check()
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.getByLabel('Tu peso').fill('80')
  await page.getByRole('button', { name: 'Ver mi PSI' }).click()

  await expect(page.getByRole('heading', { name: 'En pista' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'En calle' })).toBeVisible()
  await expect(page.locator('.psi-valor')).toHaveText(['28', '31', '29', '32'])
  await expect(page.getByText('Vuelve a esta presión antes de salir a la vía')).toBeVisible()
})

test('cambiar la moto borra las llantas; cambiar la marca de una llanta no toca la otra', async ({ page }) => {
  await page.goto('/')
  await page.locator('#moto-marca').selectOption({ label: 'Bajaj' })
  await page.locator('#moto-linea').selectOption({ label: 'Pulsar NS400Z' })
  await page.locator('#moto-anio').selectOption({ label: '2026' })
  await page.getByRole('button', { name: 'Continuar' }).click()
  await page.locator('#delantera-marca').selectOption({ label: 'Dunlop' })
  await page.locator('#delantera-linea').selectOption({ label: 'Sportmax Q-Lite' })
  await page.locator('#trasera-marca').selectOption({ label: 'Dunlop' })
  await page.locator('#trasera-linea').selectOption({ label: 'Sportmax Q-Lite' })
  await page.locator('#delantera-marca').selectOption({ label: 'Michelin' })
  await expect(page.locator('#delantera-linea')).toHaveValue('')
  await expect(page.locator('#trasera-linea option:checked')).toHaveText('Sportmax Q-Lite')

  await page.getByRole('button', { name: 'Atrás' }).click()
  await expect(page.locator('#moto-anio')).toHaveValue('2026') // «Atrás» conserva
  await page.locator('#moto-anio').selectOption({ label: '2027' }) // misma versión: conserva llantas
  await page.getByRole('button', { name: 'Continuar' }).click()
  await expect(page.locator('#trasera-linea option:checked')).toHaveText('Sportmax Q-Lite')
  await page.getByRole('button', { name: 'Atrás' }).click()
  await page.locator('#moto-marca').selectOption('') // otra moto
  await page.locator('#moto-marca').selectOption({ label: 'Bajaj' })
  await page.locator('#moto-linea').selectOption({ label: 'Pulsar NS400Z' })
  await page.locator('#moto-anio').selectOption({ label: '2026' })
  await page.getByRole('button', { name: 'Continuar' }).click()
  await expect(page.locator('#trasera-marca')).toHaveValue('')
})
