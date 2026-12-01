"""Candidate profile CRUD, Phase 2A extensions, and strict IDOR isolation tests."""

from httpx import AsyncClient


async def _register_and_token(client: AsyncClient, email: str, name: str) -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": name},
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


async def test_profile_crud_extensions_and_idor_isolation(client: AsyncClient) -> None:
    token_a = await _register_and_token(client, "usera@example.com", "User A")
    token_b = await _register_and_token(client, "userb@example.com", "User B")

    # User A automatically gets a default Master Profile on registration
    list_a = await client.get("/api/v1/profiles", headers={"Authorization": f"Bearer {token_a}"})
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1
    profile_id = list_a.json()[0]["id"]

    # Create a second role-targeted profile (multiple profiles support)
    second = await client.post(
        "/api/v1/profiles",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "name": "ML Intern Profile",
            "experience_level": "intern",
            "target_roles": ["ML Intern", "Data Science Intern"],
        },
    )
    assert second.status_code == 201
    second_id = second.json()["id"]

    # Update personal contact info & career preferences
    upd = await client.patch(
        f"/api/v1/profiles/{profile_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "headline": "Backend & AI Engineer",
            "target_roles": ["Backend Engineer"],
            "contact_json": {
                "full_name": "User A",
                "email": "usera@example.com",
                "location": "Bengaluru",
                "github_url": "https://github.com/usera",
                "linkedin_url": "https://linkedin.com/in/usera",
                "portfolio_url": "https://usera.dev",
            },
            "career_preferences_json": {
                "desired_locations": ["Bengaluru", "Remote"],
                "work_modes": ["hybrid", "remote"],
                "employment_types": ["full_time", "internship"],
                "target_salary_currency": "INR",
                "target_salary_min": 1800000,
                "availability": "Immediate",
                "relocation_open": True,
            },
        },
    )
    assert upd.status_code == 200
    assert upd.json()["headline"] == "Backend & AI Engineer"
    assert upd.json()["contact_json"]["github_url"] == "https://github.com/usera"
    assert upd.json()["career_preferences_json"]["relocation_open"] is True

    # Technical & Soft skills
    tech_skill = await client.post(
        f"/api/v1/profiles/{profile_id}/skills",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "name": "FastAPI",
            "skill_type": "technical",
            "category": "Backend",
            "proficiency": 5,
        },
    )
    assert tech_skill.status_code == 201
    assert tech_skill.json()["skill_type"] == "technical"
    skill_id = tech_skill.json()["id"]

    soft_skill = await client.post(
        f"/api/v1/profiles/{profile_id}/skills",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "name": "Technical Mentoring",
            "skill_type": "soft",
            "category": "Leadership",
            "proficiency": 4,
        },
    )
    assert soft_skill.status_code == 201
    assert soft_skill.json()["skill_type"] == "soft"

    # Work experience + Internship
    exp = await client.post(
        f"/api/v1/profiles/{profile_id}/experiences",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "role": "Backend Intern",
            "company": "Acme Corp",
            "entry_type": "internship",
            "bullets_md": "- Built **FastAPI** services handling 10k req/min",
        },
    )
    assert exp.status_code == 201
    assert exp.json()["is_internship"] is True

    proj = await client.post(
        f"/api/v1/profiles/{profile_id}/projects",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "QueryOpt", "tech_stack": ["Python", "PostgreSQL"]},
    )
    assert proj.status_code == 201

    edu = await client.post(
        f"/api/v1/profiles/{profile_id}/educations",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "institution": "State University",
            "degree": "B.S. Computer Science",
            "end_year": 2025,
            "gpa": "3.9/4.0",
        },
    )
    assert edu.status_code == 201

    cert = await client.post(
        f"/api/v1/profiles/{profile_id}/certifications",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "AWS Certified Developer", "issuer": "AWS", "credential_id": "AWS-123"},
    )
    assert cert.status_code == 201
    cert_id = cert.json()["id"]

    ach = await client.post(
        f"/api/v1/profiles/{profile_id}/achievements",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "National Hackathon Winner",
            "issuer_or_context": "SIH 2025",
            "date_label": "2025",
        },
    )
    assert ach.status_code == 201
    ach_id = ach.json()["id"]

    lang = await client.post(
        f"/api/v1/profiles/{profile_id}/languages",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "English", "proficiency": "Fluent"},
    )
    assert lang.status_code == 201
    lang_id = lang.json()["id"]

    # Verify full detail payload
    full = await client.get(
        f"/api/v1/profiles/{profile_id}", headers={"Authorization": f"Bearer {token_a}"}
    )
    assert full.status_code == 200
    body = full.json()
    assert len(body["skills"]) == 2
    assert len(body["certifications"]) == 1
    assert len(body["achievements"]) == 1
    assert len(body["languages"]) == 1

    # IDOR checks: User B cannot read, mutate, or delete any User A profile or sub-resource
    assert (
        await client.get(
            f"/api/v1/profiles/{profile_id}", headers={"Authorization": f"Bearer {token_b}"}
        )
    ).status_code == 404
    assert (
        await client.patch(
            f"/api/v1/profiles/{profile_id}",
            headers={"Authorization": f"Bearer {token_b}"},
            json={"headline": "Hacked"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/profiles/{profile_id}/skills/{skill_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/profiles/{profile_id}/certifications/{cert_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/profiles/{profile_id}/achievements/{ach_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/profiles/{profile_id}/languages/{lang_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"/api/v1/profiles/{second_id}", headers={"Authorization": f"Bearer {token_b}"}
        )
    ).status_code == 404

    # User A can delete secondary profile cleanly
    assert (
        await client.delete(
            f"/api/v1/profiles/{second_id}", headers={"Authorization": f"Bearer {token_a}"}
        )
    ).status_code == 204
