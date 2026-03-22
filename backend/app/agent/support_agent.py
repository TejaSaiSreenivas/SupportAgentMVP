"""
Customer Support Agent

Simple RAG-only pipeline: retrieve relevant documents from Oracle AI Vector
Search then generate an answer with the configured LLM.  No external
orchestration frameworks are used.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)


class SupportAgent:
    """
    Stateful support agent that answers queries purely via RAG.

    Conversation history is kept in memory (last 10 turns) so the LLM
    prompt can include recent context when relevant.
    """

    def __init__(self) -> None:
        self.conversation_history: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def process_query(
        self,
        customer_query: str,
        project_id: int,
        user_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Answer a customer query using RAG over the project knowledge base.

        Steps:
        1. Retrieve top-k relevant document chunks from Oracle vector store.
        2. Build a prompt that includes retrieved context + recent conversation.
        3. Generate an answer via the configured LLM provider.

        Args:
            customer_query: The customer's question.
            project_id:     Project ID used to scope the vector search.
            user_context:   Optional dict with user metadata (ignored in LLM
                            call but logged for observability).

        Returns:
            Dict with keys: success, response, timestamp, conversation_turn.
        """
        try:
            logger.info(
                f"SupportAgent processing query (project {project_id}): "
                f"{customer_query[:100]}"
            )

            # 1. Retrieve relevant documents
            documents = RAGService.search_documents(
                query=customer_query,
                project_id=project_id,
                top_k=5,
            )

            # 2. Generate answer (RAGService handles prompt construction)
            response_text = RAGService.generate_answer(
                query=customer_query,
                context_documents=documents,
            )

            # 3. Persist turn in history
            self._update_history(customer_query, response_text, project_id)

            return {
                "success": True,
                "response": response_text,
                "timestamp": datetime.now().isoformat(),
                "conversation_turn": len(self.conversation_history),
                "sources_used": len(documents),
            }

        except Exception as e:
            import traceback

            logger.error(
                f"SupportAgent.process_query failed | "
                f"project={project_id} | error={e}\n{traceback.format_exc()}"
            )
            return {
                "success": False,
                "error": str(e),
                "exception_type": type(e).__name__,
                "timestamp": datetime.now().isoformat(),
            }

    def get_conversation_history(self) -> List[Dict[str, Any]]:
        """Return the current in-memory conversation history."""
        return self.conversation_history

    def clear_history(self) -> None:
        """Reset conversation history."""
        self.conversation_history = []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _update_history(
        self, query: str, response: str, project_id: int
    ) -> None:
        self.conversation_history.append(
            {
                "query": query,
                "response": response,
                "timestamp": datetime.now().isoformat(),
                "project_id": project_id,
            }
        )
        # Keep only the last 10 turns to bound memory usage
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]


# ---------------------------------------------------------------------------
# Factory helper used by the chat API
# ---------------------------------------------------------------------------

def create_support_agent() -> SupportAgent:
    """Instantiate and return a new SupportAgent."""
    return SupportAgent()
