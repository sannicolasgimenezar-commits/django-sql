const leerCookie = (nombre) => document.cookie.split('; ').find((c) => c.startsWith(`${nombre}=`))?.split('=')[1] ?? ''

export async function pedir(ruta, datos) {
  let respuesta
  try {
    respuesta = await fetch(`/inventario/api/${ruta}`, datos === undefined ? undefined : {
      method: 'POST',
      // Django exige el token CSRF en cada escritura.
      headers: { 'content-type': 'application/json', 'x-csrftoken': leerCookie('csrftoken') },
      body: JSON.stringify(datos),
    })
  } catch {
    throw new Error('No hay conexión con el servidor.')
  }
  const cuerpo = await respuesta.json().catch(() => ({}))
  if (!respuesta.ok) throw new Error(cuerpo.error ?? `El servidor respondió ${respuesta.status}.`)
  return cuerpo
}
