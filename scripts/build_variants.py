"""Compila las variantes Administracion y Cafeteria de GREE."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ("administracion", "cafeteria")


def main():
    if not (PROJECT_ROOT / ".env").is_file():
        raise FileNotFoundError("Falta .env; no se puede compilar una app configurada.")

    for variant in VARIANTS:
        env = os.environ.copy()
        env["GREE_BUILD_VARIANT"] = variant
        print(f"Compilando GREE para {variant}...")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--noconfirm",
                "--clean",
                "GREE.spec",
            ],
            cwd=PROJECT_ROOT,
            env=env,
            check=True,
        )

    print("Ejecutables generados:")
    print(PROJECT_ROOT / "dist" / "GREE_Administracion.exe")
    print(PROJECT_ROOT / "dist" / "GREE_Cafeteria.exe")


if __name__ == "__main__":
    main()
