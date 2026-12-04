import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Integer, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def new_id():
    return str(uuid.uuid4())

class Domain(Base):
    __tablename__ = "domains"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    hostname: Mapped[str] = mapped_column(String(253), unique=True, index=True)
    ssl_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    dns_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    hosting_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    azure_app_service: Mapped[str | None] = mapped_column(String(255), nullable=True)
    environment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    owner_team: Mapped[str | None] = mapped_column(String(150), nullable=True)
    renewal_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str] = mapped_column(String(30), default="manual")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    certificates: Mapped[list["Certificate"]] = relationship(back_populates="domain", cascade="all, delete-orphan")

class Certificate(Base):
    __tablename__ = "certificates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    domain_id: Mapped[str] = mapped_column(ForeignKey("domains.id"), index=True)
    issuer: Mapped[str | None] = mapped_column(String(500), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    subject_alt_names: Mapped[str | None] = mapped_column(Text, nullable=True)
    hostname_match: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fingerprint_sha256: Mapped[str | None] = mapped_column(String(128), nullable=True)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    days_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="UNCHECKED")
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    check_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="scanner")
    domain: Mapped[Domain] = relationship(back_populates="certificates")

class ScanHistory(Base):
    __tablename__ = "scan_history"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    domain_id: Mapped[str] = mapped_column(ForeignKey("domains.id"), index=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    status: Mapped[str] = mapped_column(String(30))
    days_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)
    issuer: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
