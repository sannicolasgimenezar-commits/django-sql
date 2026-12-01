# 17 · Library

| Method and path | Access | Description |
|---|---|---|
| `GET /api/biblioteca/libros/?q=&pagina=` | public | books with available copies |
| `POST /api/biblioteca/libros/` | staff | create a book: `{titulo, autor, isbn}` |
| `POST /api/biblioteca/libros/<id>/prestar/` | staff | lend a copy: `{socio}` |
| `POST /api/biblioteca/prestamos/<id>/devolver/` | staff | return a loan, including its late fee |
| `GET /api/biblioteca/prestamos/vencidos/` | staff | overdue loans |

**Rules:** 14-day loans, at most 3 open loans per member, no new loans while one is overdue.

**Design decisions**

- A partial unique index guarantees that a copy cannot be on loan twice, independently of the application code.
- Concurrent requests for the same member are serialized: each loan locks that member's row (`select_for_update`) before counting open loans. A PostgreSQL test sends 8 simultaneous requests and checks that exactly 3 succeed.

**Known limitation:** members are identified by name (case-insensitive), so two people with the same name share a limit. A real system would link loans to a member record with its own identifier.
