"""
RAG (Retrieval Augmented Generation) service.

Handles Oracle AI Vector Search operations for document storage and semantic
retrieval, delegating LLM/embedding calls to the llm_provider utility.
"""

import logging
import array
from typing import List, Optional, Dict, Any

import oracledb

from app.core.config import settings
from app.core.database import OracleDatabase
from app.services.parser import extract_text, chunk_text
from app.utils.llm_provider import generate_embeddings, generate_text

logger = logging.getLogger(__name__)


class RAGService:
    """
    Service for Retrieval Augmented Generation using Oracle AI Vector Search.

    Vectors are stored in the RAG_DOCUMENT_CHUNKS table alongside their source
    text and metadata, enabling multi-tenant semantic search filtered by
    project_id.
    """

    _initialized: bool = False

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------

    @classmethod
    def initialize(cls) -> None:
        """
        Verify Oracle connectivity and ensure the vector table exists.
        Call once at application startup.
        """
        if cls._initialized:
            logger.warning("RAGService already initialized")
            return

        try:
            cls._ensure_table_exists()
            cls._initialized = True
            provider = "Vertex AI" if settings.USE_VERTEX_AI else "Google GenAI"
            logger.info(f"RAGService initialized (Oracle Vector Search + {provider})")
        except Exception as e:
            logger.error(f"Error initializing RAGService: {e}")
            raise

    @classmethod
    def _ensure_table_exists(cls) -> None:
        """
        Create RAG_DOCUMENT_CHUNKS if it does not already exist.
        Oracle 23ai VECTOR type is used for storing embeddings.
        """
        ddl = f"""
            CREATE TABLE RAG_DOCUMENT_CHUNKS (
                ID              NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                DOCUMENT_ID     NUMBER          NOT NULL,
                PROJECT_ID      NUMBER          NOT NULL,
                ORGANIZATION_ID NUMBER,
                FILENAME        VARCHAR2(500)   NOT NULL,
                CHUNK_INDEX     NUMBER          NOT NULL,
                CHUNK_TEXT      CLOB            NOT NULL,
                EMBEDDING       VECTOR({settings.VECTOR_SIZE}, FLOAT32),
                CREATED_AT      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
            )
        """
        idx_project = "CREATE INDEX idx_rag_project_id  ON RAG_DOCUMENT_CHUNKS (PROJECT_ID)"
        idx_doc     = "CREATE INDEX idx_rag_document_id ON RAG_DOCUMENT_CHUNKS (DOCUMENT_ID)"

        conn = OracleDatabase.get_connection()
        try:
            cursor = conn.cursor()
            # Check if the table already exists
            cursor.execute(
                "SELECT COUNT(*) FROM user_tables WHERE table_name = 'RAG_DOCUMENT_CHUNKS'"
            )
            (count,) = cursor.fetchone()
            if count == 0:
                cursor.execute(ddl)
                cursor.execute(idx_project)
                cursor.execute(idx_doc)
                conn.commit()
                logger.info("Table RAG_DOCUMENT_CHUNKS created")
            else:
                logger.info("Table RAG_DOCUMENT_CHUNKS already exists")
        except Exception as e:
            conn.rollback()
            logger.error(f"Error ensuring RAG_DOCUMENT_CHUNKS table: {e}")
            raise
        finally:
            cursor.close()
            OracleDatabase.release_connection(conn)

    # -------------------------------------------------------------------------
    # Embedding helpers (delegates to llm_provider)
    # -------------------------------------------------------------------------

    @classmethod
    def generate_embeddings(cls, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts via the configured provider."""
        return generate_embeddings(texts)

    # -------------------------------------------------------------------------
    # Document ingestion
    # -------------------------------------------------------------------------

    @classmethod
    def upsert_documents(
        cls,
        project_id: int,
        document_id: int,
        chunks: List[str],
        filename: str,
        organization_id: Optional[int] = None,
    ) -> None:
        """
        Generate embeddings for chunk texts and upsert them into Oracle.

        Existing rows for the same document_id + project_id are deleted first
        to ensure idempotency.

        Args:
            project_id:      ID of the project that owns the document.
            document_id:     ID of the document record in Oracle metadata tables.
            chunks:          List of text chunks from the document.
            filename:        Original filename.
            organization_id: Optional organization ID.
        """
        # Remove outdated chunks for this document first (idempotent ingest)
        cls.delete_document(document_id=document_id, project_id=project_id)

        embeddings = generate_embeddings(chunks)

        rows = []
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            # oracledb accepts a Python array for VECTOR columns
            vec = array.array("f", embedding)
            rows.append((document_id, project_id, organization_id, filename, idx, chunk, vec))

        sql = """
            INSERT INTO RAG_DOCUMENT_CHUNKS
                (DOCUMENT_ID, PROJECT_ID, ORGANIZATION_ID, FILENAME, CHUNK_INDEX, CHUNK_TEXT, EMBEDDING)
            VALUES
                (:1, :2, :3, :4, :5, :6, :7)
        """

        conn = OracleDatabase.get_connection()
        try:
            cursor = conn.cursor()
            cursor.executemany(sql, rows)
            conn.commit()
            logger.info(
                f"Upserted {len(rows)} chunks for document {document_id} (project {project_id})"
            )
        except Exception as e:
            conn.rollback()
            logger.error(f"Error upserting document chunks to Oracle: {e}")
            raise
        finally:
            cursor.close()
            OracleDatabase.release_connection(conn)

    # -------------------------------------------------------------------------
    # Semantic search
    # -------------------------------------------------------------------------

    @classmethod
    def search_documents(
        cls,
        query: str,
        project_id: int,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Perform vector similarity search in Oracle filtered by project_id.

        Args:
            query:      Natural language search query.
            project_id: Project ID for multi-tenant isolation.
            top_k:      Maximum number of results to return.

        Returns:
            List of dicts with keys: text, filename, score, chunk_index, document_id.
        """
        query_embedding = generate_embeddings([query])[0]
        query_vec = array.array("f", query_embedding)

        sql = """
            SELECT
                CHUNK_TEXT,
                FILENAME,
                CHUNK_INDEX,
                DOCUMENT_ID,
                VECTOR_DISTANCE(EMBEDDING, :query_vec, COSINE) AS SCORE
            FROM RAG_DOCUMENT_CHUNKS
            WHERE PROJECT_ID = :project_id
            ORDER BY SCORE ASC
            FETCH FIRST :top_k ROWS ONLY
        """

        conn = OracleDatabase.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, query_vec=query_vec, project_id=project_id, top_k=top_k)
            rows = cursor.fetchall()

            documents = [
                {
                    "text":        row[0].read() if hasattr(row[0], "read") else row[0],
                    "filename":    row[1],
                    "chunk_index": row[2],
                    "document_id": row[3],
                    "score":       float(row[4]),
                }
                for row in rows
            ]

            logger.info(
                f"Found {len(documents)} relevant documents for project {project_id}"
            )
            return documents

        except Exception as e:
            logger.error(f"Error searching Oracle vector store: {e}")
            raise
        finally:
            cursor.close()
            OracleDatabase.release_connection(conn)

    # -------------------------------------------------------------------------
    # Answer generation
    # -------------------------------------------------------------------------

    @classmethod
    def generate_answer(
        cls,
        query: str,
        context_documents: List[Dict[str, Any]],
    ) -> str:
        """
        Build a RAG prompt from retrieved documents and generate an answer.

        Args:
            query:              User query.
            context_documents:  Retrieved documents from search.

        Returns:
            Generated answer string.
        """
        if not context_documents:
            context = "No relevant documents found in the knowledge base."
        else:
            context = "\n\n".join(
                f"Source: {doc['filename']}\n{doc['text']}"
                for doc in context_documents
            )

        prompt = (
            "You are a helpful customer support assistant. "
            "Answer the following question using only the provided context. "
            "If the context does not contain enough information, say so honestly.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n"
            "Answer:"
        )

        return generate_text(prompt)

    # -------------------------------------------------------------------------
    # End-to-end document processing
    # -------------------------------------------------------------------------

    @classmethod
    def process_and_ingest_document(
        cls,
        file_path: str,
        project_id: int,
        document_id: int,
        filename: str,
        organization_id: Optional[int] = None,
    ) -> None:
        """
        Full pipeline: extract text -> chunk -> embed -> store in Oracle.

        Args:
            file_path:       Path to the uploaded file.
            project_id:      Owning project ID.
            document_id:     Document record ID in Oracle metadata tables.
            filename:        Original filename.
            organization_id: Optional organization ID.
        """
        logger.info(f"Processing document: {filename} (project {project_id})")

        text = extract_text(file_path)
        logger.info(f"Extracted {len(text)} characters from {filename}")

        chunks = chunk_text(text, chunk_size=500, overlap=100)

        cls.upsert_documents(
            project_id=project_id,
            document_id=document_id,
            chunks=chunks,
            filename=filename,
            organization_id=organization_id,
        )

        logger.info(
            f"Document {document_id} fully processed and ingested for project {project_id}"
        )

    # -------------------------------------------------------------------------
    # Document deletion
    # -------------------------------------------------------------------------

    @classmethod
    def delete_document(cls, document_id: int, project_id: int) -> None:
        """
        Delete all vector chunks for a document from Oracle.

        Args:
            document_id: Document ID to delete.
            project_id:  Project ID for additional safety filter.
        """
        sql = """
            DELETE FROM RAG_DOCUMENT_CHUNKS
            WHERE DOCUMENT_ID = :document_id
              AND PROJECT_ID   = :project_id
        """
        conn = OracleDatabase.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, document_id=document_id, project_id=project_id)
            conn.commit()
            logger.info(
                f"Deleted embeddings for document {document_id} from project {project_id}"
            )
        except Exception as e:
            conn.rollback()
            logger.error(f"Error deleting document from Oracle: {e}")
            raise
        finally:
            cursor.close()
            OracleDatabase.release_connection(conn)
