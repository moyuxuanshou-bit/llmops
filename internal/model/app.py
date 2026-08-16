
from sqlalchemy import Column, String, DateTime, UUID, text, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from internal.extension import db


class App(db.Model):
    """AI应用基础模型类"""
    __tablename__ = "app"

    id = Column(PG_UUID, primary_key=True, server_default=text("uuid_generate_v4()"))
    name = Column(String(255), nullable=False, server_default=text("''::character varying"))
    description = Column(Text, nullable=False, server_default=text("''::text"))
    status = Column(String(255), nullable=False, server_default=text("''::character varying"))
    created_at = Column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP(0)"))
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(0)"),
        server_onupdate=text("CURRENT_TIMESTAMP(0)"),
    )