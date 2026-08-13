from fastapi import APIRouter

from localkeep.hub.routes import banks, memories, search

api_router = APIRouter()
api_router.include_router(banks.router)
api_router.include_router(memories.router)
api_router.include_router(search.router)
