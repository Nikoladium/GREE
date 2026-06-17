"""Cifrado client-side de campos PII antes de sincronizar con Turso.

Usa Fernet (AES-128-CBC + HMAC-SHA256) con una clave simetrica almacenada
en la variable de entorno PII_ENCRYPTION_KEY.

Politica de seguridad: FAIL-CLOSED.
- Si la clave no existe o es invalida, el cifrado FALLA y la sincronizacion
  se aborta. Nunca se envia PII en texto plano a Turso.
- El descifrado tolera valores historicos en texto plano (pre-cifrado) pero
  falla ruidosamente si detecta un error de clave incorrecta (token corrupto
  con firma HMAC invalida).
"""

from __future__ import annotations

import os


class EncryptionError(Exception):
    """Error fatal de cifrado.  Aborta la sincronizacion."""


# ─── Singleton Fernet ────────────────────────────────────────────────

_fernet = None
_initialized = False


def _get_fernet():
    """Devuelve el objeto Fernet o lanza EncryptionError.

    Nunca devuelve None: si la clave falta o es invalida, la excepcion
    impide que el flujo de sincronizacion continue.
    """
    global _fernet, _initialized
    if _initialized:
        return _fernet
    _initialized = True

    key = os.getenv("PII_ENCRYPTION_KEY", "").strip()
    if not key:
        raise EncryptionError(
            "PII_ENCRYPTION_KEY no esta definida en el entorno. "
            "La sincronizacion no puede continuar sin clave de cifrado."
        )
    try:
        from cryptography.fernet import Fernet

        _fernet = Fernet(key.encode())
    except Exception as exc:
        raise EncryptionError(
            f"PII_ENCRYPTION_KEY es invalida: {exc}"
        ) from exc

    return _fernet


# ─── API publica ─────────────────────────────────────────────────────

def encrypt_pii(value: str | None) -> str | None:
    """Cifra un valor de texto.  Devuelve None/'' sin modificar.

    Si el cifrado falla por cualquier motivo, lanza EncryptionError
    para impedir que el dato viaje en texto plano.
    """
    if value is None:
        return None
    if not isinstance(value, str) or value == "":
        return value

    f = _get_fernet()
    try:
        return f.encrypt(value.encode("utf-8")).decode("ascii")
    except Exception as exc:
        raise EncryptionError(
            f"Fallo al cifrar valor PII: {exc}"
        ) from exc


def decrypt_pii(value: str | None) -> str | None:
    """Descifra un valor de texto.  Devuelve None/'' sin modificar.

    Tolerancia legacy: si el valor NO tiene formato Fernet (no empieza
    con 'gAAAAA'), se asume que es un registro historico pre-cifrado y
    se devuelve tal cual.  Esto permite una migracion progresiva.

    Si el valor SI tiene formato Fernet pero la clave es incorrecta
    (HMAC invalido), lanza EncryptionError — esto indica un mismatch
    de claves que debe investigarse.
    """
    if value is None:
        return None
    if not isinstance(value, str) or value == "":
        return value

    # Registro historico en texto plano: tolerar sin descifrar.
    if not value.startswith("gAAAAA"):
        return value

    f = _get_fernet()
    try:
        return f.decrypt(value.encode("ascii")).decode("utf-8")
    except Exception as exc:
        raise EncryptionError(
            f"Fallo al descifrar valor PII (posible mismatch de clave): {exc}"
        ) from exc


# ─── Mapa de campos PII ─────────────────────────────────────────────

PII_FIELDS: dict[str, tuple[str, ...]] = {
    "personas": ("nombre", "email", "telefono", "comentarios"),
    "responsables": ("nombre",),
}
