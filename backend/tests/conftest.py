from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_contract():
    return {
        "title": "Website Redesign Agreement",
        "client_name": "Acme Studio",
        "freelancer_name": "Piyush Pradhan",
        "source_type": "pasted_text",
        "tags": ["freelance", "website", "design"],
        "content": """
        Payment Terms
        The Client shall pay the Contractor USD 4,000 for the website redesign project. The Contractor may invoice 50 percent upon signing and 50 percent upon acceptance of final deliverables. Payment is due within 15 days of invoice receipt.

        Deliverables
        The Contractor shall deliver wireframes, a responsive website prototype, and production-ready frontend pages. The Client must provide brand assets and feedback within 5 business days after each milestone review.

        Renewal and Termination
        This agreement starts on June 1, 2026 and ends on August 31, 2026. Either party may terminate the agreement with at least 14 days written notice. Late payment or material breach may pause delivery work.

        Confidentiality
        The Contractor must keep Client materials confidential and may not share unpublished assets without written permission.
        """,
    }

