"""Chat and grounded answer orchestration endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ValidationError
from app.core.security import get_current_user, AuthenticatedUser
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.agent import get_grounded_agent

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def ask_question(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Executes PaperQA grounded retrieval and answer synthesis.
    
    1. Enforces tenant scope and authorized document IDs.
    2. Runs hybrid vector + BM25 retrieval with Reciprocal Rank Fusion.
    3. Evaluates evidence coverage and abstains if evidence is insufficient.
    4. Generates grounded claims with verified page citations.
    """
    question = request.question.strip()
    if not question:
        raise ValidationError("Question cannot be empty.")

    agent = get_grounded_agent()
    response = await agent.execute_chat(
        question=question,
        owner_id=current_user.id,
        db=db,
        document_ids=request.document_ids,
        conversation_id=request.conversation_id,
    )
    return response
