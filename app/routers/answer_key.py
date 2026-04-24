"""
API router for answer key CRUD operations.
"""

from fastapi import APIRouter, HTTPException

from app.models.schemas import AnswerKey
from app.utils.helpers import (
    save_answer_key,
    load_answer_key,
    list_answer_keys,
    delete_answer_key,
)

router = APIRouter(prefix="/api/answer-keys", tags=["Answer Keys"])


@router.post("/", response_model=AnswerKey)
async def create_answer_key(answer_key: AnswerKey):
    """Create a new answer key."""
    saved = save_answer_key(answer_key)
    return saved


@router.get("/")
async def get_all_answer_keys():
    """List all saved answer keys."""
    return list_answer_keys()


@router.get("/{key_id}", response_model=AnswerKey)
async def get_answer_key(key_id: str):
    """Get a specific answer key by ID."""
    key = load_answer_key(key_id)
    if key is None:
        raise HTTPException(status_code=404, detail=f"Answer key '{key_id}' not found")
    return key


@router.put("/{key_id}", response_model=AnswerKey)
async def update_answer_key(key_id: str, answer_key: AnswerKey):
    """Update an existing answer key."""
    existing = load_answer_key(key_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Answer key '{key_id}' not found")
    answer_key.id = key_id
    saved = save_answer_key(answer_key)
    return saved


@router.delete("/{key_id}")
async def remove_answer_key(key_id: str):
    """Delete an answer key."""
    deleted = delete_answer_key(key_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Answer key '{key_id}' not found")
    return {"message": f"Answer key '{key_id}' deleted"}
