"""Top-level API router."""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.conversations import router as conversations_router
from app.api.routes.family_messages import router as family_messages_router
from app.api.routes.family_reminders import router as family_reminders_router
from app.api.routes.family_visibility import router as family_visibility_router
from app.api.routes.health import router as health_router
from app.api.routes.medicine import router as medicine_router
from app.api.routes.memories import router as memories_router
from app.api.routes.music import router as music_router
from app.api.routes.pairing import router as pairing_router
from app.api.routes.safety import router as safety_router
from app.api.routes.travel import router as travel_router
from app.api.routes.voice import router as voice_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router, prefix="/api/v1")
api_router.include_router(pairing_router, prefix="/api/v1")
api_router.include_router(voice_router, prefix="/api/v1")
api_router.include_router(conversations_router, prefix="/api/v1")
api_router.include_router(memories_router, prefix="/api/v1")
api_router.include_router(medicine_router, prefix="/api/v1")
api_router.include_router(music_router, prefix="/api/v1")
api_router.include_router(safety_router, prefix="/api/v1")
api_router.include_router(travel_router, prefix="/api/v1")
api_router.include_router(family_messages_router, prefix="/api/v1")
api_router.include_router(family_reminders_router, prefix="/api/v1")
api_router.include_router(family_visibility_router, prefix="/api/v1")
