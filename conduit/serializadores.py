from . import jwt


def perfil(usuario, sigue: bool = False) -> dict:
    return {"username": usuario.get_username(), "bio": usuario.perfil.bio, "following": sigue}


def yo(usuario) -> dict:
    return {"username": usuario.get_username(), "email": usuario.perfil.email, "bio": usuario.perfil.bio,
            "token": jwt.emitir(usuario.pk)}


def articulo(a) -> dict:
    return {
        "slug": a.slug, "title": a.titulo, "description": a.descripcion, "body": a.cuerpo,
        "tags": sorted(e.nombre for e in a.etiquetas.all()),
        "createdAt": a.creado.isoformat(), "updatedAt": a.actualizado.isoformat(),
        "favorited": a.favorito, "favoritesCount": a.n_favoritos, "author": perfil(a.autor, a.sigue),
    }


def comentario(c, sigue: bool) -> dict:
    return {"id": c.pk, "body": c.cuerpo, "createdAt": c.creado.isoformat(), "author": perfil(c.autor, sigue)}
