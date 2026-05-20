"""Migrador del módulo legacy "Empresas + Dominios" del monolito.

Lee un *snapshot* del monolito (lista de dicts) y proyecta filas en
``tenants.Empresa`` + ``tenants.EmpresaDomain`` de core-platform.

Reglas:
- **No duplicar**: si una ``Empresa`` con el mismo ``id`` o ``schema_name``
  ya existe localmente, no se sobrescribe; se cuenta como ``skipped``.
- **No pisar iam-service**: cualquier fila que tenga ``last_sync_at`` no nulo
  se considera proyectada desde iam y NO se toca aquí.
- **Emite eventos**: por cada alta o actualización, encola
  ``iam.tenant.created.v1`` en el outbox. Esto permite que consumers
  downstream se enteren y reproyecten.
- **dry-run**: ``apply=False`` simula y devuelve el report sin escribir.

Formato del snapshot:
    [
        {
            "id": "<uuid>",
            "schema_name": "demo",
            "domain": "demo.gesprecon.local",
            "nombre": "Demo",
            "nit": "900000000-1",
        },
        ...
    ]
"""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from django.db import transaction

from common.outbox import enqueue_event
from tenants.models import Empresa, EmpresaDomain

logger = logging.getLogger(__name__)


@dataclass
class MigrationReport:
    created: int = 0
    updated: int = 0
    skipped_already_synced: int = 0
    skipped_existing: int = 0
    invalid: int = 0
    events_emitted: int = 0
    dry_run: bool = False
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "created": self.created,
            "updated": self.updated,
            "skipped_already_synced": self.skipped_already_synced,
            "skipped_existing": self.skipped_existing,
            "invalid": self.invalid,
            "events_emitted": self.events_emitted,
            "dry_run": self.dry_run,
            "errors": list(self.errors),
        }


def load_snapshot(path: Path) -> list[dict]:
    """Carga un JSON con la lista de empresas legacy."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("El snapshot debe ser una lista de objetos JSON.")
    return data


_REQUIRED_FIELDS = ("id", "schema_name", "nombre", "nit")


def _validate(row: dict) -> tuple[bool, str | None]:
    missing = [f for f in _REQUIRED_FIELDS if not row.get(f)]
    if missing:
        return False, f"faltan campos {missing}"
    try:
        uuid.UUID(str(row["id"]))
    except (ValueError, TypeError):
        return False, "id no es UUID válido"
    return True, None


def _placeholder_email(tenant_id: uuid.UUID) -> str:
    return f"tenant-{tenant_id}@migrator.gesprecon.local"


def _enqueue_created_event(empresa: Empresa) -> None:
    enqueue_event(
        "iam.tenant.created.v1",
        {
            "tenant_id": str(empresa.id),
            "schema_name": empresa.schema_name,
            "domain": _primary_domain(empresa) or "",
            "nombre": empresa.nombre,
            "nit": empresa.nit,
        },
        tenant_id=empresa.id,
    )


def _primary_domain(empresa: Empresa) -> str | None:
    dom = EmpresaDomain.objects.filter(tenant=empresa, is_primary=True).first()
    return dom.domain if dom else None


@transaction.atomic
def migrate(
    rows: Iterable[dict],
    *,
    apply: bool = True,
) -> MigrationReport:
    """Aplica (o simula) la migración del snapshot.

    Implementado dentro de ``transaction.atomic()``. Si ``apply=False`` se
    revierte la TX al final mediante ``sp.rollback`` (savepoint).
    """
    report = MigrationReport(dry_run=not apply)
    sid = transaction.savepoint()

    for row in rows:
        ok, err = _validate(row)
        if not ok:
            report.invalid += 1
            report.errors.append(f"{row.get('id', '?')}: {err}")
            continue

        tenant_id = uuid.UUID(str(row["id"]))
        existing = Empresa.objects.filter(id=tenant_id).first()
        if existing is not None:
            # ya viene proyectada desde iam → no la pisamos.
            report.skipped_existing += 1
            continue
        # ¿conflicto por schema_name?
        if Empresa.objects.filter(schema_name=row["schema_name"]).exists():
            report.errors.append(
                f"{tenant_id}: schema_name '{row['schema_name']}' ya en uso por otra fila"
            )
            report.invalid += 1
            continue

        empresa = Empresa(
            id=tenant_id,
            schema_name=row["schema_name"].lower(),
            nombre=row["nombre"],
            nit=row["nit"],
            email=row.get("email") or _placeholder_email(tenant_id),
            activa=bool(row.get("activa", True)),
        )
        empresa.save()
        report.created += 1

        domain_name = row.get("domain")
        if domain_name:
            EmpresaDomain.objects.update_or_create(
                domain=domain_name,
                defaults={"tenant": empresa, "is_primary": True},
            )

        _enqueue_created_event(empresa)
        report.events_emitted += 1

    if not apply:
        transaction.savepoint_rollback(sid)
    else:
        transaction.savepoint_commit(sid)

    return report
