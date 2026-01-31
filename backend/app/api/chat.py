from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query
)
from fastapi.responses import StreamingResponse
from typing import Optional
import json
import logging

from app.models.user import UserDB
from app.api.deps import get_current_user
from app.agent.support_agent import CustomerSupportCrew, create_support_crew
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/chat', tags=["chat"])

# Global crew instance
_crew_instance: Optional[CustomerSupportCrew] = None


def get_crew() -> CustomerSupportCrew:
    """Get or create the support crew instance"""
    global _crew_instance
    if _crew_instance is None:
        _crew_instance = create_support_crew()
        logger.info("CustomerSupportCrew initialized")
    return _crew_instance

@router.post(
    "/",
    status_code=status.HTTP_200_OK,
    summary="Chat with AI Support Agent",
    description="Send a query and receive AI-generated answer using RAG, Oracle DB, or both based on query type"
)
async def chat(
    query: str = Query(..., description="User query", min_length=1),
    project_id: int = Query(..., description="Project ID to search documents in"),
    current_user: UserDB = Depends(get_current_user)
) -> StreamingResponse:
    """
    Chat endpoint with intelligent support agent.
    
    **Process:**
    1. Verify user has access to the specified project
    2. Agent analyzes query and classifies type (Knowledge Base, Real-Time Data, or Hybrid)
    3. Routes to appropriate tools:
       - Knowledge Base queries → RAG (Qdrant + Gemini embeddings)
       - Real-time data queries → Oracle Database
       - Hybrid queries → Both RAG and Oracle DB
    4. Response synthesizer combines results
    5. Returns comprehensive answer
    
    **Query Parameters:**
    - **query**: Your question (required)
    - **project_id**: Project ID to search documents in (required)
    
    **Examples:**
    - "What is your refund policy?" → Uses RAG
    - "What is the status of order #12345?" → Uses Oracle DB
    - "My order is delayed, what is your policy?" → Uses both
    """
    try:
        logger.info(f"Chat request from user {current_user.id} (project {project_id}): {query[:100]}")
        
        # Verify user has access to the project
        from app.api.deps import verify_user_has_project_access
        has_access = await verify_user_has_project_access(current_user.id, project_id)
        if not has_access:
            logger.warning(f"User {current_user.id} attempted to access project {project_id} without permission")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this project"
            )
        
        # Get crew instance and process query
        def generate():
            try:
                crew = get_crew()
                
                # Process query through the agent crew
                result = crew.process_query(
                    customer_query=query,
                    project_id=project_id,
                    user_context={
                        "user_id": current_user.id,
                        "user_email": current_user.email,
                        "user_name": f"{current_user.first_name} {current_user.last_name or ''}".strip()
                    }
                )
                
                if result["success"]:
                    # Get the response text
                    response_text = result["response"]
                    
                    # Stream the response in chunks (sentence by sentence)
                    import re
                    sentences = re.split(r'(?<=[.!?])\s+', response_text)
                    
                    for sentence in sentences:
                        if sentence.strip():
                            yield sentence + " "
                            # Small delay for streaming effect (optional)
                            # import time
                            # time.sleep(0.01)
                    
                    logger.info(f"Chat completed for user {current_user.id}, project {project_id}")
                else:
                    # Log full error details for debugging
                    error_details = {
                        "error": result.get('error', 'Unknown error'),
                        "exception": result.get('exception'),
                        "exception_type": result.get('exception_type'),
                        "input_received": result.get('input_received') or result.get('filters_received') or result.get('received'),
                        "developer_note": result.get('developer_note'),
                        "full_result": result
                    }
                    logger.error(f"Error processing query - Full details: {json.dumps(error_details, indent=2, default=str)}")
                    error_msg = f"Error processing query: {result.get('error', 'Unknown error')}"
                    yield f"{error_msg}"
            
            except Exception as e:
                logger.error(f"Error in agent processing: {e}", exc_info=True)
                yield f"Error generating response: {str(e)}"
        
        return StreamingResponse(
            content=generate(),
            media_type="text/plain",
            headers={"X-Content-Type-Options": "nosniff"}
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )