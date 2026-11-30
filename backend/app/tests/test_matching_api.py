import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.deps import get_db
from app.db.base import Base
from app.main import app
from app.models import Scholarship
from app.tests.helpers import apply_csrf


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with test_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with test_session() as session:
        for tier in range(4):
            session.add(
                Scholarship(
                    scholarship_id=f"M-{tier}",
                    title=f"Award {tier}",
                    level="Master",
                    university_name=f"University {tier}",
                    scholarship_type="Fully Funded",
                    host_country="Germany",
                    ielts_required=tier > 0,
                    ielts_band=f"{tier * 2 + 4}+" if tier else None,
                    ielts_tier=tier,
                    fields_list=["Engineering & Technology"],
                    docs_list=[],
                    deadline_kind="unspecified",
                    selection_ratio_percent=10 - tier,
                    is_active=True,
                    search_text=f"award {tier}",
                    source_data={
                        "total_funding_score": "4",
                        "IELTS_band_recommendation": f"{tier * 2 + 4}+" if tier else "",
                    },
                )
            )
        session.commit()
        session.add(
            Scholarship(
                scholarship_id="US-0",
                title="US Social Science Award",
                level="Master",
                university_name="Example University",
                scholarship_type="Fully Funded",
                host_country="United States",
                ielts_required=False,
                ielts_band=None,
                ielts_tier=0,
                fields_list=["Social Sciences"],
                docs_list=[],
                deadline_kind="unspecified",
                selection_ratio_percent=8,
                is_active=True,
                search_text="us social science award",
                source_data={"total_funding_score": "4"},
            )
        )
        session.commit()
        session.add(
            Scholarship(
                scholarship_id="JP-2",
                title="Japan Social Science Award",
                level="Master",
                university_name="Example University",
                scholarship_type="Fully Funded",
                host_country="Japan",
                ielts_required=True,
                ielts_band="6+",
                ielts_tier=2,
                fields_list=["Social Sciences"],
                docs_list=[],
                deadline_kind="unspecified",
                selection_ratio_percent=6,
                is_active=True,
                search_text="japan social science award",
                source_data={"total_funding_score": "4"},
            )
        )
        session.commit()
    with TestClient(app) as test_client:
        apply_csrf(test_client)
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_onboarding_profile_persists_and_match_uses_it(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "match@example.com", "password": "test-password-123", "full_name": "Match Student"},
    )
    saved = client.put(
        "/api/onboarding/step",
        json={
            "origin_country": "Pakistan",
            "target_level": "Master",
            "host_countries": ["Germany"],
            "fields_of_study": ["Engineering & Technology"],
            "ielts_status": "taking_7",
            "gpa_scale": "4.0",
            "gpa_value": 3.4,
            "funding_preference": "with_stipend",
            "onboarding_step": 7,
        },
    )
    assert saved.status_code == 200
    assert client.get("/api/onboarding").json()["profile"]["gpa_4_equivalent"] == 3.4

    response = client.post("/api/scholarships/match", json={"page": 1, "page_size": 2})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert len(payload["items"]) == 2
    assert {item["ielts_tier"] for item in payload["items"]} <= {0, 1, 2}
    assert payload["facets"]["host_country"] == {"Germany": 3}


def test_matching_accepts_masters_alias_and_explains_empty_filters(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "alias@example.com", "password": "test-password-123", "full_name": "Alias Student"},
    )
    saved = client.put(
        "/api/onboarding/step",
        json={
            "origin_country": "Pakistan",
            "target_level": "Masters",
            "host_countries": ["Germany"],
            "fields_of_study": ["Engineering & Technology"],
            "ielts_status": "taking_7",
            "gpa_scale": "4.0",
            "gpa_value": 3.4,
            "funding_preference": "with_stipend",
            "onboarding_step": 7,
        },
    )
    assert saved.status_code == 200

    response = client.post("/api/scholarships/match", json={"page": 1, "page_size": 10})
    assert response.status_code == 200
    assert response.json()["total"] == 3

    filtered = client.post("/api/scholarships/match", json={"country": ["France"]})
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 0
    assert "Clear the filters" in filtered.json()["message"]


def test_legacy_saved_destination_does_not_empty_matches(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "legacy-country@example.com", "password": "test-password-123", "full_name": "Legacy Country"},
    )
    saved = client.put(
        "/api/onboarding/step",
        json={
            "origin_country": "Pakistan",
            "target_level": "Master",
            "host_countries": ["Korea, Republic of"],
            "fields_of_study": ["Engineering & Technology"],
            "ielts_status": "taking_8",
            "gpa_scale": "4.0",
            "gpa_value": 3.4,
            "funding_preference": "with_stipend",
            "onboarding_step": 7,
        },
    )
    assert saved.status_code == 200

    response = client.post("/api/scholarships/match", json={"page": 1, "page_size": 10})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert "message" not in payload
    assert "fallback" not in payload


def test_fallback_relaxes_destination_without_changing_ielts_gate(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={
            "email": "fallback-country@example.com",
            "password": "test-password-123",
            "full_name": "Fallback Country",
        },
    )
    saved = client.put(
        "/api/onboarding/step",
        json={
            "origin_country": "Pakistan",
            "target_level": "Master",
            "host_countries": ["Japan"],
            "fields_of_study": [],
            "ielts_status": "not_taking",
            "gpa_scale": "4.0",
            "gpa_value": 3.9,
            "funding_preference": "any",
            "onboarding_step": 7,
        },
    )
    assert saved.status_code == 200

    response = client.post("/api/scholarships/match", json={"page": 1, "page_size": 10})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 2
    assert {item["ielts_tier"] for item in payload["items"]} == {0}
    assert payload["fallback"]["applied"] is True
    assert payload["fallback"]["relaxed"] == ["destination"]
    assert "destinations" in payload["fallback"]["message"]


def test_fallback_relaxes_field_before_destination(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "fallback-field@example.com", "password": "test-password-123", "full_name": "Fallback Field"},
    )
    saved = client.put(
        "/api/onboarding/step",
        json={
            "origin_country": "Pakistan",
            "target_level": "Master",
            "host_countries": ["Germany"],
            "fields_of_study": ["Social Sciences"],
            "ielts_status": "taking_7",
            "gpa_scale": "4.0",
            "gpa_value": 3.9,
            "funding_preference": "any",
            "onboarding_step": 7,
        },
    )
    assert saved.status_code == 200

    response = client.post("/api/scholarships/match", json={"page": 1, "page_size": 10})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert payload["fallback"]["relaxed"] == ["field"]
    assert "fields" in payload["fallback"]["message"]


def test_gpa_convert_tool_returns_percentage_and_equivalent(client: TestClient) -> None:
    response = client.post("/api/tools/gpa-convert", json={"scale": "percentage", "value": 82})
    assert response.status_code == 200
    assert response.json() == {"percentage": 82.0, "gpa_4_equivalent": 3.82}


def test_gpa_convert_rejects_values_outside_selected_scale(client: TestClient) -> None:
    response = client.post("/api/tools/gpa-convert", json={"scale": "4.0", "value": 4.2})
    assert response.status_code == 422


def test_public_catalog_filter_and_detail_search_fallback(client: TestClient) -> None:
    listing = client.get("/api/scholarships", params={"q": "award 2", "country": "Germany", "page_size": 5})
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["scholarship_id"] == "M-2"

    detail = client.get("/api/scholarships/M-2")
    assert detail.status_code == 200
    assert detail.json()["application_url_is_search_fallback"] is True
    assert "google.com/search" in detail.json()["application_url"]
    assert detail.json()["IELTS_band_recommendation"] == "8+"


def test_public_catalog_similar_and_compare(client: TestClient) -> None:
    similar = client.get("/api/scholarships/M-1/similar")
    assert similar.status_code == 200
    assert len(similar.json()) == 3

    compared = client.post("/api/scholarships/compare", json={"ids": ["M-1", "M-3"]})
    assert compared.status_code == 200
    assert {item["scholarship_id"] for item in compared.json()} == {"M-1", "M-3"}
