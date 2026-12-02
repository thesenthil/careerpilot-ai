"""Master API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    ai,
    applications,
    ats,
    auth,
    coding,
    copilot,
    github,
    health,
    interviews,
    jobs,
    profiles,
    resources,
    resumes,
    roadmap,
    skills,
    uploads,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(ai.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(profiles.router)
api_router.include_router(resumes.router)
api_router.include_router(uploads.router)
api_router.include_router(ats.router)
api_router.include_router(jobs.router)
api_router.include_router(copilot.router)
api_router.include_router(applications.router)
api_router.include_router(github.router)
api_router.include_router(skills.router)
api_router.include_router(roadmap.router)
api_router.include_router(resources.resources_router)
api_router.include_router(resources.projects_router)
api_router.include_router(coding.router)
api_router.include_router(interviews.router)
