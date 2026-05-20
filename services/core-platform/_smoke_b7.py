"""Smoke test E2E B7 — emisores + JSON Schemas + dispatcher.

Flujo:
 1. POST /api/empresas/ → core.tenant.created.v1 → outbox
 2. PATCH /api/empresas/{id}/ → core.tenant.updated.v1 → outbox
 3. POST /api/vigencias/ con estado=ABIERTA → core.vigencia.opened.v1
 4. POST /api/vigencias/{id}/cerrar/ → core.vigencia.closed.v1
 5. POST /api/vigencias/{id}/abrir/ → core.vigencia.opened.v1
 6. POST /api/festivos/ → core.festivo.created.v1
 7. DELETE /api/festivos/{id}/ → core.festivo.deleted.v1
 8. Dispatcher publica todos → Redis Streams (fakeredis)
 9. Validar JSON Schemas contra payloads
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core_platform.settings.dev")
django.setup()

import fakeredis  # noqa: E402
import jsonschema  # noqa: E402
import jwt  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402
from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402
from jwt.algorithms import RSAAlgorithm  # noqa: E402

from common.models import Outbox  # noqa: E402
from core_platform.auth import jwks_cache  # noqa: E402
from core_platform.worker.dispatcher import OutboxDispatcher  # noqa: E402
from tenants.models import Empresa  # noqa: E402

# ---- 1. Setup JWT + JWKS override ----
private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
public_jwk = json.loads(RSAAlgorithm.to_jwk(private_key.public_key()))
public_jwk.update({"kid": "test-kid", "use": "sig", "alg": "RS256"})
jwks_cache._singleton = None
cache_inst = jwks_cache.JWKSCache(jwks_url="http://test", ttl_seconds=300)
cache_inst._apply_jwks({"keys": [public_jwk]})
cache_inst._fetched_at = time.time()
jwks_cache._singleton = cache_inst

pem = private_key.private_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption(),
)

def make_token():
    now = int(time.time())
    return jwt.encode(
        {"sub": str(uuid.uuid4()), "iat": now, "exp": now + 3600,
         "iss": settings.JWT_ISSUER, "aud": settings.JWT_AUDIENCE,
         "scopes": []},
        pem, algorithm="RS256", headers={"kid": "test-kid"},
    )


# Empresa (tenant) se crea en schema public → host público.
# Vigencias / Festivos son TENANT_APPS → host del tenant.
PUBLIC_HOST = "public.localhost"
TOKEN = make_token()
auth_pub = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}", "HTTP_HOST": PUBLIC_HOST}

from tenants.models import Empresa, EmpresaDomain  # noqa: E402

# Asegurar tenant "public" con dominio para enrutar empresa CRUD al schema public.
public_tenant, _ = Empresa.objects.get_or_create(
    schema_name="public",
    defaults={"nombre": "Public", "nit": "000000000-0", "tipo": "PUBLICA",
              "departamento": "CUNDINAMARCA", "ciudad": "Bogotá",
              "codigo_dane_municipio": "11001", "email": "public@gesprecon.local"},
)
EmpresaDomain.objects.get_or_create(
    domain=PUBLIC_HOST, defaults={"tenant": public_tenant, "is_primary": True}
)

Outbox.objects.all().delete()

c = Client()

# ---- 2. POST empresa ----
print("=== 1. POST /api/empresas/ ===")
suffix = str(uuid.uuid4().int)[:8]   # solo dígitos para cumplir regex de NIT
nit = f"9{suffix}-1"
r = c.post("/api/empresas/", data=json.dumps({
    "schema_name": f"emp{suffix}",
    "nombre": f"Empresa Test {suffix}",
    "nit": nit,
    "tipo": "PUBLICA",
    "subtipo_entidad": "",
    "departamento": "CUNDINAMARCA",
    "ciudad": "Bogotá",
    "codigo_dane_municipio": "11001",
    "email": f"test-{suffix}@gesprecon.local",
}), content_type="application/json", **auth_pub)
print(f"  status={r.status_code} body={r.content[:200].decode(errors='ignore')}")
empresa_id = r.json()["id"] if r.status_code == 201 else None
schema_name = r.json().get("schema_name") if r.status_code == 201 else None
print(f"  empresa_id={empresa_id} schema={schema_name}")

# Registrar dominio para poder operar en el schema del tenant.
TENANT_HOST = f"{schema_name}.gesprecon.localhost"
EmpresaDomain.objects.create(tenant_id=empresa_id, domain=TENANT_HOST, is_primary=True)
auth_tenant = {"HTTP_AUTHORIZATION": f"Bearer {TOKEN}", "HTTP_HOST": TENANT_HOST}

# ---- 3. PATCH empresa ----
print()
print("=== 2. PATCH /api/empresas/{id}/ ===")
r = c.patch(f"/api/empresas/{empresa_id}/",
            data=json.dumps({"nombre": f"Empresa Test {suffix} EDITADA"}),
            content_type="application/json", **auth_pub)
print(f"  status={r.status_code}")

# ---- 4. POST vigencia (ABIERTA) ----
print()
print("=== 3. POST /api/vigencias/ (estado=ABIERTA) ===")
r = c.post("/api/vigencias/", data=json.dumps({
    "empresa": empresa_id,
    "anio": 2027,
    "estado": "ABIERTA",
    "fecha_apertura": "2027-01-02",
}), content_type="application/json", **auth_tenant)
print(f"  status={r.status_code}")
vig_id = r.json()["id"] if r.status_code == 201 else None
print(f"  vigencia_id={vig_id}")

# ---- 5. cerrar vigencia ----
print()
print(f"=== 4. POST /api/vigencias/{vig_id}/cerrar/ ===")
r = c.post(f"/api/vigencias/{vig_id}/cerrar/", **auth_tenant)
print(f"  status={r.status_code} estado={r.json().get('estado')}")

# ---- 6. abrir vigencia ----
print()
print(f"=== 5. POST /api/vigencias/{vig_id}/abrir/ ===")
r = c.post(f"/api/vigencias/{vig_id}/abrir/", **auth_tenant)
print(f"  status={r.status_code} estado={r.json().get('estado')}")

# ---- 7. POST festivo ----
print()
print("=== 6. POST /api/festivos/ ===")
r = c.post("/api/festivos/", data=json.dumps({
    "empresa": empresa_id,
    "fecha": "2027-09-15",
    "nombre": "Aniv Empresa Test",
    "es_recurrente": True,
}), content_type="application/json", **auth_tenant)
print(f"  status={r.status_code}")
fest_id = r.json()["id"] if r.status_code == 201 else None
print(f"  festivo_id={fest_id}")

# ---- 8. DELETE festivo ----
print()
print(f"=== 7. DELETE /api/festivos/{fest_id}/ ===")
r = c.delete(f"/api/festivos/{fest_id}/", **auth_tenant)
print(f"  status={r.status_code}")

# ---- 9. Inspeccionar outbox ----
print()
print("=== Outbox antes del dispatcher ===")
for ev in Outbox.objects.order_by("created_at"):
    print(f"  {ev.event_type:35s} processed={ev.processed_at} id={str(ev.id)[:8]}")
print(f"  total={Outbox.objects.count()} pendientes={Outbox.objects.filter(processed_at__isnull=True).count()}")

# ---- 10. Dispatcher con fakeredis ----
print()
print("=== Dispatcher publica a Redis Streams (fakeredis) ===")
fake = fakeredis.FakeRedis(decode_responses=False)
dispatcher = OutboxDispatcher(batch_size=100, idle_seconds=0.1)
dispatcher._client = fake
processed = dispatcher.run_once()
print(f"  procesados={processed} (published={dispatcher.stats.published} failed={dispatcher.stats.failed})")

# ---- 11. Validar JSON Schemas ----
print()
print("=== Validar JSON Schemas contra payloads ===")
SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "shared" / "events" / "core"
SCHEMA_MAP = {
    "core.tenant.created.v1":   "tenant_created.schema.json",
    "core.tenant.updated.v1":   "tenant_updated.schema.json",
    "core.vigencia.opened.v1":  "vigencia_opened.schema.json",
    "core.vigencia.closed.v1":  "vigencia_closed.schema.json",
    "core.festivo.created.v1":  "festivo_created.schema.json",
    "core.festivo.deleted.v1":  "festivo_deleted.schema.json",
}

stream_keys = sorted(k.decode() for k in fake.keys("events.*"))
counts_per_event: dict[str, int] = {}
for key in stream_keys:
    event_type = key.replace("events.", "")
    schema_file = SCHEMAS_DIR / SCHEMA_MAP[event_type]
    with schema_file.open(encoding="utf-8") as f:
        schema = json.load(f)
    entries = fake.xread({key: 0}, count=10)[0][1]
    for msg_id, data in entries:
        envelope = json.loads(data[b"payload"].decode())
        try:
            jsonschema.validate(envelope["data"], schema)
            mark = "✓"
        except jsonschema.ValidationError as e:
            mark = f"✗ {e.message[:80]}"
        counts_per_event[event_type] = counts_per_event.get(event_type, 0) + 1
        print(f"  {mark} {event_type} (msg_id={msg_id.decode()})")
        print(f"     data={json.dumps(envelope['data'], ensure_ascii=False)[:140]}")

print()
print("=== Resumen ===")
expected = {
    "core.tenant.created.v1": 1,
    "core.tenant.updated.v1": 1,
    "core.vigencia.opened.v1": 2,   # POST create ABIERTA + abrir action
    "core.vigencia.closed.v1": 1,
    "core.festivo.created.v1": 1,
    "core.festivo.deleted.v1": 1,
}
ok = True
for evt, want in expected.items():
    got = counts_per_event.get(evt, 0)
    mark = "✓" if got == want else "✗"
    if got != want:
        ok = False
    print(f"  {mark} {evt:35s} want={want} got={got}")
print()
print("=== B7 SMOKE:", "TODO OK" if ok else "FALLAS DETECTADAS", "===")
