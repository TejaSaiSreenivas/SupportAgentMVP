from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query
)
from fastapi.responses import StreamingResponse
from google.genai import types

from app.models.user import UserDB
from app.api.deps import get_current_user
from app.core.config import settings
from app.services.rag_service import RAGService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/playground', tags=["rag"])

@router.post(
    "/",
    status_code=status.HTTP_200_OK,
    summary="Chat with RAG (streaming)",
    description="Send a query and receive AI-generated answer based on uploaded documents"
)
async def playground(
    query: str = Query(..., description="User query", min_length=1),
    project_id: int = Query(..., description="Project ID to search documents in"),
    top_k: int = Query(5, ge=1, le=20, description="Number of documents to retrieve"),
    current_user: UserDB = Depends(get_current_user)
) -> StreamingResponse:
    """
    Chat endpoint with Retrieval Augmented Generation.
    
    **Process:**
    1. Verify user has access to the specified project
    2. Convert query to embedding (Google Gemini API)
    3. Search Qdrant **filtered strictly by project_id** for relevant documents
    4. Send query + context to Gemini 2.5 Flash
    5. Stream response back to client
    
    **Query Parameters:**
    - **query**: Your question (required)
    - **project_id**: Project ID to search documents in (required)
    - **top_k**: Number of documents to use for context (default 5, max 20)
    
    Returns a streaming response with the generated answer.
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
        
        # Search for relevant documents (filtered by project_id)
        try:
            documents = RAGService.search_documents(
                query=query,
                project_id=project_id,
                top_k=top_k
            )
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to search documents"
            )
        
        if not documents:
            logger.info(f"No documents found for project {project_id}")
            return StreamingResponse(
                content=iter(["No relevant documents found for your query. Please upload documents first."]),
                media_type="text/plain"
            )
        
        logger.info(f"Found {len(documents)} documents for project {project_id}")
        
        # Generate streaming response
        def generate():
            try:
                # Build context from documents
                context_text = "\n\n".join([
                    f"**{doc['filename']}** (relevance: {doc['score']:.2f})\n{doc['text']}"
                    for doc in documents
                ])
                
                # Create prompt
                prompt = f"""You are a helpful assistant. Answer the following question based on the provided context from the organization's documents.

Context from documents:
{context_text}

User Question: {query}

Please provide a clear, helpful answer based on the context. If the context doesn't contain information to answer the question, say so politely."""
                
                # Stream from Gemini API
                from google import genai
                
                client = genai.Client(api_key=settings.GOOGLE_API_KEY)
                response = client.models.generate_content_stream(
                    model=settings.GEMINI_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        max_output_tokens=1024,
                        top_p=0.95,
                    )
                )
                
                for chunk in response:
                    # Access text from the chunk properly
                    if hasattr(chunk, 'text') and chunk.text:
                        yield chunk.text
                    elif hasattr(chunk, 'candidates') and chunk.candidates:
                        for candidate in chunk.candidates:
                            if hasattr(candidate, 'content') and candidate.content:
                                if hasattr(candidate.content, 'parts'):
                                    for part in candidate.content.parts:
                                        if hasattr(part, 'text') and part.text:
                                            yield part.text
                
                logger.info(f"Streaming response completed for project {project_id}")
            
            except Exception as e:
                logger.error(f"Error in streaming generation: {e}")
                yield f"\n\nError generating response: {str(e)}"
        
        return StreamingResponse(
            content=generate(),
            media_type="text/plain",
            headers={"X-Content-Type-Options": "nosniff"}
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in playground endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )