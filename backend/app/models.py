from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    client_name: Mapped[str] = mapped_column(String(255), default="")
    freelancer_name: Mapped[str] = mapped_column(String(255), default="")
    source_type: Mapped[str] = mapped_column(String(80), default="pasted_text")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    chunks: Mapped[list["ClauseChunk"]] = relationship("ClauseChunk", back_populates="contract", cascade="all, delete-orphan")
    analyses: Mapped[list["ContractAnalysis"]] = relationship("ContractAnalysis", back_populates="contract", cascade="all, delete-orphan")


class ClauseChunk(Base):
    __tablename__ = "clause_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id"), nullable=False, index=True)
    chunk_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    section: Mapped[str] = mapped_column(String(150), default="contract")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    keywords_json: Mapped[str] = mapped_column(Text, default="[]")
    character_start: Mapped[int] = mapped_column(Integer, default=0)
    character_end: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    contract: Mapped[Contract] = relationship("Contract", back_populates="chunks")


class ContractAnalysis(Base):
    __tablename__ = "contract_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id"), nullable=False, index=True)
    analysis_json: Mapped[str] = mapped_column(Text, nullable=False)
    guardrail_json: Mapped[str] = mapped_column(Text, nullable=False)
    model_metadata_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    contract: Mapped[Contract] = relationship("Contract", back_populates="analyses")

