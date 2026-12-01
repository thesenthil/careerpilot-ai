"""Candidate profile CRUD and strict IDOR isolation tests."""

from httpx import AsyncClient


async def _register_and_token(client: AsyncClient, email: str, name: str) -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": name},
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


async def test_profile_crud_and_idor_isolation(client: AsyncClient) -> None:
    token_a = await _register_and_token(client, "usera@example.com", "User A")
    token_b = await _register_and_token(client, "userb@example.com", "User B")

    # User A automatically gets a default Master Profile on registration
    list_a = await client.get("/api/v1/profiles", headers={"Authorization": f"Bearer {token_a}"})
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1
    profile_id = list_a.json()[0]["id"]

    # User A updates profile and adds skill, experience, project, education
    upd = await client.patch(
        f"/api/v1/profiles/{profile_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"headline": "Backend & AI Engineer", "target_roles": ["Backend Engineer"]},
    )
    assert upd.status_code == 200
    assert upd.json()["headline"] == "Backend & AI Engineer"

    skill = await client.post(
        f"/api/v1/profiles/{profile_id}/skills",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "FastAPI", "category": "Backend", "proficiency": 5},
    )
    assert skill.status_code == 201
    skill_id = skill.json()["id"]

    exp = await client.post(
        f"/api/v1/profiles/{profile_id}/experiences",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "role": "Software Engineer",
            "company": "Acme Corp",
            "bullets_md": "- Built **FastAPI** services handling 10k req/min",
        },
    )
    assert exp.status_code == 201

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
        },
    )
    assert edu.status_code == 201

    # IDOR checks: User B cannot read, modify, add skills to, or delete User A's profile
    b_get = await client.get(
        f"/api/v1/profiles/{profile_id}", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert b_get.status_code == 404

    b_patch = await client.patch(
        f"/api/v1/profiles/{profile_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"headline": "Hacked"},
    )
    assert b_patch.status_code == 404

    b_del_skill = await client.delete(
        f"/api/v1/profiles/{profile_id}/skills/{skill_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert b_del_skill.status_code == 404

    b_del = await client.delete(
        f"/api/v1/profiles/{profile_id}", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert b_del.status_code == 404
