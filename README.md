# backend_portafolio_2.0

Backend (Django + DRF) del portafolio. Expone `/api/projects/` y `/api/experience/`,
que consume el frontend Next.js desplegado en Vercel.

## Variables de entorno

Ver `.env.example`.

| Variable | Descripción |
| --- | --- |
| `DJANGO_SECRET_KEY` | Secret key de Django. |
| `DEBUG` | `True` para desarrollo. |
| `DATABASE_URL` | Cadena de conexión a la base de datos. |
| `FRONTEND_REVALIDATE_URL` | Endpoint de revalidación del frontend, p. ej. `https://<dominio>.vercel.app/api/revalidate`. |
| `REVALIDATE_SECRET` | Secreto compartido con el frontend (cabecera `x-revalidate-secret`). Mismo valor en Vercel y Railway. |

## Revalidación del frontend

Al crear, editar o borrar un `Projects` o una `Experience` (desde el admin o la API), el
backend hace `POST` a `FRONTEND_REVALIDATE_URL` con `{"tag": "projects"}` o
`{"tag": "experience"}`. La llamada se hace después del commit, en segundo plano y con un
timeout de 5 s; los errores se registran en el log y no afectan al guardado. Los cambios de
una misma transacción se agrupan en una sola petición por tag.

Si `FRONTEND_REVALIDATE_URL` o `REVALIDATE_SECRET` no están definidas, no se hace nada.

## Tests

```bash
DEBUG=True DATABASE_URL=sqlite:///db.sqlite3 python manage.py test
```
