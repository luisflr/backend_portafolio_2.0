"""Revalidación bajo demanda de la caché del frontend (Next.js en Vercel).

Cuando cambian los datos que sirven /api/projects/ o /api/experience/, se hace
POST a FRONTEND_REVALIDATE_URL con {"tag": "<tag>"} y la cabecera
x-revalidate-secret. Si falta alguna de las dos variables de entorno no se hace
nada, para que el entorno local funcione sin configurarlas.

Las peticiones se envían después del commit (transaction.on_commit) y en un hilo
aparte, así que nunca bloquean ni rompen el guardado. Los tags pedidos dentro de
una misma transacción (p. ej. un formulario del admin con inlines o la acción
"borrar seleccionados") se agrupan y se envía una sola petición por tag.
"""

import logging
import os
import threading

import requests
from django.db import transaction

logger = logging.getLogger(__name__)

TAG_PROJECTS = "projects"
TAG_EXPERIENCE = "experience"

REQUEST_TIMEOUT_SECONDS = 5

_state = threading.local()


def _get_config():
    url = os.environ.get("FRONTEND_REVALIDATE_URL", "").strip()
    secret = os.environ.get("REVALIDATE_SECRET", "").strip()
    if not url or not secret:
        return None
    return url, secret


def _pending_tags():
    tags = getattr(_state, "tags", None)
    if tags is None:
        tags = _state.tags = set()
    return tags


def request_revalidation(tag):
    """Programa la revalidación de `tag` para cuando se confirme la transacción."""
    if _get_config() is None:
        return
    _pending_tags().add(tag)
    # Fuera de un bloque atómico on_commit ejecuta el callback en el acto.
    # Dentro, se registra un callback por llamada, pero el primero que corre
    # vacía el conjunto y los demás no encuentran nada que enviar.
    transaction.on_commit(_flush)


def _flush():
    tags = _pending_tags()
    if not tags:
        return
    to_send = sorted(tags)
    tags.clear()
    _run_in_background(lambda: _send_all(to_send))


def _run_in_background(func):
    threading.Thread(target=func, name="frontend-revalidate", daemon=True).start()


def _send_all(tags):
    config = _get_config()
    if config is None:
        return
    url, secret = config
    for tag in tags:
        try:
            response = requests.post(
                url,
                json={"tag": tag},
                headers={"x-revalidate-secret": secret},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            if response.status_code != 200:
                logger.warning(
                    "Revalidación del tag %r falló: HTTP %s %s",
                    tag, response.status_code, response.text[:200],
                )
            else:
                logger.info("Revalidación del tag %r correcta", tag)
        except Exception:
            logger.exception("Error llamando al endpoint de revalidación (tag %r)", tag)
