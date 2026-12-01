# 18 · Enrollment with a waiting list

| Method and path | Access |
|---|---|
| `GET /api/cursos/` | public |
| `POST /api/cursos/<id>/inscribir/` `{email}` | staff |
| `POST /api/cursos/<id>/baja/` `{email}` | staff |

**The problem:** two simultaneous requests for the last seat can both read "seats available".

**The solution:** each operation opens a transaction and locks the course row (`select_for_update`). The test runs 12 enrollments across 8 threads against a capacity of 3; it fails if the lock is removed.

When a confirmed enrollment is cancelled, the first person on the waiting list is promoted.
