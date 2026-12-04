from datetime import datetime, timezone
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from .database import Base, engine, get_db
from .models import Domain, Certificate, ScanHistory
from .scanner import inspect_certificate
from .importer import read_inventory

Base.metadata.create_all(bind=engine)
app = FastAPI(title="SSL Certificate Management API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/domains")
def create_domain(payload: dict, db: Session = Depends(get_db)):
    hostname = str(payload.get("hostname", "")).strip().lower().rstrip(".")
    if not hostname or "/" in hostname or ":" in hostname:
        raise HTTPException(400, "hostname must be a plain DNS hostname")
    existing = db.scalar(select(Domain).where(Domain.hostname == hostname))
    if existing:
        raise HTTPException(409, "Domain already exists")
    domain = Domain(hostname=hostname, ssl_provider=payload.get("ssl_provider"),
                    dns_provider=payload.get("dns_provider"), hosting_provider=payload.get("hosting_provider"),
                    azure_app_service=payload.get("azure_app_service"), environment=payload.get("environment"),
                    owner_team=payload.get("owner_team"), renewal_enabled=False, source="manual")
    db.add(domain); db.commit(); db.refresh(domain)
    return {"id": domain.id, "hostname": domain.hostname}

@app.get("/api/domains")
def list_domains(db: Session = Depends(get_db)):
    domains = db.scalars(select(Domain).order_by(Domain.hostname)).all()
    result = []
    for d in domains:
        c = db.scalar(select(Certificate).where(Certificate.domain_id == d.id).order_by(Certificate.last_checked_at.desc()))
        result.append({"id": d.id, "hostname": d.hostname, "ssl_provider": d.ssl_provider,
                       "dns_provider": d.dns_provider, "azure_app_service": d.azure_app_service,
                       "renewal_enabled": d.renewal_enabled, "source": d.source,
                       "certificate": None if not c else {"issuer": c.issuer, "valid_until": c.valid_until,
                       "days_remaining": c.days_remaining, "status": c.status, "last_checked_at": c.last_checked_at,
                       "check_error": c.check_error}})
    return result


@app.get("/api/dashboard/summary")
def summary(db: Session = Depends(get_db)):
    statuses = (
        "VALID",
        "WARNING",
        "NEED_RENEW",
        "EXPIRED",
        "CHECK_FAILED",
        "UNCHECKED",
    )

    # Ambil hanya sertifikat hasil scan terbaru untuk setiap domain.
    latest_certificate_id = (
        select(Certificate.id)
        .where(Certificate.domain_id == Domain.id)
        .order_by(
            Certificate.last_checked_at.desc(),
            Certificate.id.desc()
        )
        .limit(1)
        .correlate(Domain)
        .scalar_subquery()
    )

    # Hitung status berdasarkan sertifikat terbaru setiap domain.
    rows = db.execute(
        select(Certificate.status, func.count(Domain.id))
        .select_from(Domain)
        .outerjoin(
            Certificate,
            Certificate.id == latest_certificate_id
        )
        .group_by(Certificate.status)
    ).all()

    counts = {status: 0 for status in statuses}

    for status, total in rows:
        key = status if status else "UNCHECKED"
        if key in counts:
            counts[key] = total

    domains = db.scalar(select(func.count(Domain.id))) or 0

    return {
        "total_domains": domains,
        **{key.lower(): value for key, value in counts.items()}
    }


@app.post("/api/import")
async def import_inventory(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(413, "Maximum import size is 5 MB")
    try:
        rows = read_inventory(file.filename or "", content)
    except Exception as exc:
        raise HTTPException(400, str(exc))
    created, updated, skipped = 0, 0, 0
    for row in rows:
        hostname = row.pop("hostname")
        existing = db.scalar(select(Domain).where(Domain.hostname == hostname))
        if existing:
            for key, value in row.items():
                if key != "source" and value not in (None, ""):
                    setattr(existing, key, value)
            updated += 1
        else:
            db.add(Domain(hostname=hostname, **row)); created += 1
    db.commit()
    return {"created": created, "updated": updated, "skipped": skipped, "rows_read": len(rows)}

@app.post("/api/domains/{domain_id}/scan")
def scan_domain(domain_id: str, db: Session = Depends(get_db)):
    domain = db.get(Domain, domain_id)
    if not domain:
        raise HTTPException(404, "Domain not found")
    try:
        data = inspect_certificate(domain.hostname)
        cert = Certificate(domain_id=domain.id, **data, last_checked_at=datetime.now(timezone.utc), source="scanner")
        db.add(cert)
        history = ScanHistory(domain_id=domain.id, status=data["status"], days_remaining=data["days_remaining"], issuer=data["issuer"])
    except Exception as exc:
        cert = Certificate(domain_id=domain.id, status="CHECK_FAILED", check_error=str(exc),
                           last_checked_at=datetime.now(timezone.utc), source="scanner")
        db.add(cert)
        history = ScanHistory(domain_id=domain.id, status="CHECK_FAILED", error=str(exc))
    db.add(history); db.commit(); db.refresh(cert)
    return {"hostname": domain.hostname, "status": cert.status, "days_remaining": cert.days_remaining,
            "issuer": cert.issuer, "valid_until": cert.valid_until, "error": cert.check_error}

@app.post("/api/scan-all")
def scan_all(db: Session = Depends(get_db)):
    domains = db.scalars(select(Domain)).all()
    results = []
    for d in domains:
        try:
            data = inspect_certificate(d.hostname)
            cert = Certificate(domain_id=d.id, **data, last_checked_at=datetime.now(timezone.utc), source="scanner")
            history = ScanHistory(domain_id=d.id, status=data["status"], days_remaining=data["days_remaining"], issuer=data["issuer"])
        except Exception as exc:
            cert = Certificate(domain_id=d.id, status="CHECK_FAILED", check_error=str(exc),
                               last_checked_at=datetime.now(timezone.utc), source="scanner")
            history = ScanHistory(domain_id=d.id, status="CHECK_FAILED", error=str(exc))
        db.add(cert); db.add(history)
        results.append({"hostname": d.hostname, "status": cert.status})
    db.commit()
    return {"scanned": len(results), "results": results}
