// Levanta Django con una base temporal y recorre la interfaz en un navegador real.
import assert from 'node:assert/strict'
import { execFileSync, spawn } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'

const raiz = fileURLToPath(new URL('../..', import.meta.url))
const base = `${raiz}/e2e.sqlite3`
const clave = randomBytes(12).toString('hex') // credencial de prueba, distinta en cada ejecución
const env = { ...process.env, DJANGO_DEBUG: '1', SQLITE_RUTA: base, DJANGO_SUPERUSER_PASSWORD: clave }
const django = (...args) => execFileSync('python', ['manage.py', ...args], { cwd: raiz, env, stdio: 'pipe' })

rmSync(base, { force: true })
django('migrate')
django('createsuperuser', '--noinput', '--username', 'prueba', '--email', 'prueba@example.com')
const servidor = spawn('python', ['manage.py', 'runserver', '127.0.0.1:8765', '--noreload'], { cwd: raiz, env, stdio: 'ignore' })
const navegador = await chromium.launch()
try {
  const p = await navegador.newPage()
  p.setDefaultTimeout(8000)
  const errores = []
  p.on('pageerror', (e) => errores.push(e.message))
  for (let i = 0; ; i++) {
    try { await p.goto('http://127.0.0.1:8765/inventario/'); break } catch (e) {
      if (i > 40) throw e
      await new Promise((r) => setTimeout(r, 250))
    }
  }
  await p.getByRole('link', { name: 'Iniciar sesión para editar' }).click()
  await p.locator('#id_username').fill('prueba')
  await p.locator('#id_password').fill(clave)
  await p.locator('[type=submit]').click()
  await p.getByText('Sesión: prueba').waitFor()
  await p.getByText('Nuevo artículo').click()
  await p.getByLabel('Código').fill('caf-1')
  await p.getByLabel('Nombre').fill('Café en grano')
  await p.getByLabel('Stock mínimo').fill('2')
  await p.getByRole('button', { name: 'Crear artículo' }).click()
  await p.getByRole('button', { name: 'Café en grano' }).click()
  await p.getByLabel('Cantidad').fill('5')
  await p.getByRole('button', { name: 'Registrar entrada' }).click()
  await p.getByText('+5').waitFor()
  await p.getByLabel('Cantidad').fill('9')
  await p.getByRole('button', { name: 'Registrar salida' }).click()
  assert.match(await p.getByRole('alert').textContent(), /quedan 5/)
  await p.getByLabel('Cantidad').fill('4')
  await p.getByRole('button', { name: 'Registrar salida' }).click()
  await p.locator('tr.bajo').waitFor()
  await p.getByText('-4', { exact: true }).waitFor()
  if (process.env.CAPTURAS) await p.screenshot({ path: `${process.env.CAPTURAS}/inventario.png`, fullPage: true })
  await p.setViewportSize({ width: 360, height: 740 })
  assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'desborda en el teléfono')
  assert.deepEqual(errores, [])
  console.log('ok  inventario')
} finally {
  await navegador.close()
  servidor.kill()
  rmSync(base, { force: true })
}
