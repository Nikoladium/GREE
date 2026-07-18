"""Disparador de sincronizacion automatica en segundo plano."""

import logging
import os
import threading

from services import sync_service


_lock = threading.Lock()
_timer = None
_running = False
_last_status = {
    "state": "idle",
    "reason": "",
    "message": "",
}


def _enabled():
    value = os.getenv("AUTO_SYNC_ENABLED", "1").strip().lower()
    return value not in ("0", "false", "no", "off")


def get_status():
    with _lock:
        return dict(_last_status)


def _set_status(state, reason="", message=""):
    with _lock:
        _last_status.update(
            {
                "state": state,
                "reason": reason,
                "message": message,
            }
        )


def _run_sync(reason):
    global _running
    with _lock:
        if _running:
            return
        _running = True
    _set_status("syncing", reason)
    try:
        sync_service.sync_bidirectional()
        _set_status("synced", reason)
    except Exception as exc:
        logging.warning("Auto sync failed after %s: %s", reason, exc)
        _set_status("pending", reason, str(exc))
    finally:
        with _lock:
            _running = False


def schedule_sync(reason, delay=None):
    """Programa una sincronizacion no bloqueante.

    La operacion local ya debe estar guardada antes de llamar a esta funcion.
    Si no hay internet o Turso falla, la app sigue funcionando en local.
    """

    global _timer
    if not _enabled():
        _set_status("disabled", reason)
        return

    if delay is None:
        delay = float(os.getenv("AUTO_SYNC_DELAY_SECONDS", "1.5"))
    with _lock:
        if _timer is not None:
            _timer.cancel()
        _timer = threading.Timer(delay, _run_sync, args=(reason,))
        _timer.daemon = True
        _timer.start()
        _last_status.update(
            {
                "state": "scheduled",
                "reason": reason,
                "message": "",
            }
        )
