import { StrictMode, useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { pedir } from './api'
import './estilos.css'

function Movimientos({ articulo, alCambiar }) {
  const [lista, setLista] = useState([])
  const [cantidad, setCantidad] = useState('')
  const [nota, setNota] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const cargar = useCallback(() => pedir(`articulos/${articulo.id}/movimientos/`).then((r) => setLista(r.movimientos)), [articulo.id])
  useEffect(() => { cargar().catch((e) => setError(e.message)) }, [cargar])

  async function enviar(signo) {
    const n = Number(cantidad)
    if (!Number.isInteger(n) || n <= 0) return setError('Escribí una cantidad entera mayor que cero.')
    setEnviando(true)
    try {
      await pedir(`articulos/${articulo.id}/movimientos/`, { cantidad: signo * n, nota })
      setCantidad('')
      setNota('')
      setError('')
      await Promise.all([cargar(), alCambiar()])
    } catch (e) {
      setError(e.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <section aria-label={`Movimientos de ${articulo.nombre}`}>
      <h2>{articulo.nombre}</h2>
      <form onSubmit={(e) => { e.preventDefault(); enviar(1) }}>
        <label>Cantidad <input inputMode="numeric" value={cantidad} onChange={(e) => setCantidad(e.target.value)} /></label>
        <label>Nota <input value={nota} onChange={(e) => setNota(e.target.value)} maxLength={200} /></label>
        <button disabled={enviando}>Registrar entrada</button>
        <button type="button" className="salida" disabled={enviando} onClick={() => enviar(-1)}>Registrar salida</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <ul>
        {lista.map((m) => (
          <li key={m.id}><b>{m.cantidad > 0 ? `+${m.cantidad}` : m.cantidad}</b> {m.nota} <small>{m.usuario}, {new Date(m.creado).toLocaleString('es-AR')}</small></li>
        ))}
      </ul>
    </section>
  )
}

function Alta({ alCrear }) {
  const [error, setError] = useState('')
  async function enviar(e) {
    e.preventDefault()
    const formulario = e.currentTarget
    const d = Object.fromEntries(new FormData(formulario))
    try {
      await pedir('articulos/', { ...d, minimo: Number(d.minimo) })
      formulario.reset()
      setError('')
      await alCrear()
    } catch (x) {
      setError(x.message)
    }
  }
  return (
    <details>
      <summary>Nuevo artículo</summary>
      <form onSubmit={enviar}>
        <label>Código <input name="sku" required maxLength={20} /></label>
        <label>Nombre <input name="nombre" required maxLength={120} /></label>
        <label>Stock mínimo <input name="minimo" type="number" min="0" defaultValue="0" required /></label>
        <button>Crear artículo</button>
      </form>
      {error && <p role="alert">{error}</p>}
    </details>
  )
}

function App() {
  const [sesion, setSesion] = useState(null)
  const [articulos, setArticulos] = useState(null)
  const [soloBajos, setSoloBajos] = useState(false)
  const [elegido, setElegido] = useState(null)
  const [error, setError] = useState('')
  const cargar = useCallback(() => pedir('articulos/').then((r) => setArticulos(r.articulos)), [])
  useEffect(() => {
    Promise.all([pedir('sesion/').then(setSesion), cargar()]).catch((e) => setError(e.message))
  }, [cargar])

  if (error) return <main><p role="alert">{error}</p></main>
  if (!articulos || !sesion) return <main><p>Cargando…</p></main>
  const visibles = articulos.filter((a) => !soloBajos || a.bajo)
  const actual = articulos.find((a) => a.id === elegido)

  return (
    <main>
      <header>
        <h1>Inventario</h1>
        {sesion.usuario ? <span>Sesión: {sesion.usuario}</span> : <a href="/admin/login/?next=/inventario/">Iniciar sesión para editar</a>}
      </header>
      <label className="filtro"><input type="checkbox" checked={soloBajos} onChange={(e) => setSoloBajos(e.target.checked)} /> Solo lo que hay que reponer</label>
      <div className="tabla">
        <table>
          <thead><tr><th>Código</th><th>Artículo</th><th>Stock</th><th>Mínimo</th></tr></thead>
          <tbody>
            {visibles.map((a) => (
              <tr key={a.id} className={a.bajo ? 'bajo' : ''}>
                <td>{a.sku}</td>
                <td>{sesion.puede_editar ? <button type="button" onClick={() => setElegido(a.id)}>{a.nombre}</button> : a.nombre}</td>
                <td>{a.stock}{a.bajo && <span className="oculto"> (reponer)</span>}</td>
                <td>{a.minimo}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {visibles.length === 0 && <p>{soloBajos ? 'No hay nada para reponer.' : 'Todavía no hay artículos.'}</p>}
      {sesion.puede_editar && <Alta alCrear={cargar} />}
      {sesion.puede_editar && actual && <Movimientos key={actual.id} articulo={actual} alCambiar={cargar} />}
    </main>
  )
}

createRoot(document.getElementById('raiz')).render(<StrictMode><App /></StrictMode>)
