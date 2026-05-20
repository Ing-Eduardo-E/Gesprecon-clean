"""Valida OpenAPI specs del monorepo.

Uso:
    python scripts/check_openapi.py                       # valida todos los specs
    python scripts/check_openapi.py path/to/spec.yaml ... # valida los pasados

Exit code:
    0  todo OK
    1  al menos uno falló
"""

from __future__ import annotations

import sys
from glob import glob
from pathlib import Path

import yaml
from openapi_spec_validator import validate


def main(args: list[str]) -> int:
    if args:
        targets = [Path(a) for a in args]
    else:
        targets = [Path(p) for p in glob("shared/contracts/*.openapi.yaml")]

    if not targets:
        print("No hay OpenAPI specs en shared/contracts/. Nada que validar.")
        return 0

    failures = 0
    for path in targets:
        if not path.exists():
            print(f"✗ {path}: no existe")
            failures += 1
            continue

        try:
            with path.open(encoding="utf-8") as f:
                spec = yaml.safe_load(f)
            validate(spec)
            paths_count = len(spec.get("paths", {}))
            schemas_count = len(spec.get("components", {}).get("schemas", {}))
            print(f"✓ {path}  (paths={paths_count}, schemas={schemas_count})")
        except Exception as exc:  # noqa: BLE001
            print(f"✗ {path}: {exc}")
            failures += 1

    if failures:
        print(f"\n{failures} spec(s) inválido(s).")
        return 1

    print("\nTodos los specs son válidos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
