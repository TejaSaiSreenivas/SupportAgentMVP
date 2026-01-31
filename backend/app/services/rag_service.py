'''
RAG (Retrieval Augmented Generation) service.
Handles Qdrant vector database operations and Google Gemini API interactions.
'''

import logging
from typing import List, Optional, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
# OLD: Using google genai API
# from google import genai
# from google.genai import types
# NEW: Using Vertex AI
from google.cloud import aiplatform
from vertexai.language_models import TextEmbeddingModel
from vertexai.generative_models import GenerativeModel
import vertexai
from app.core.config import settings
from app.services.parser import extract_text, chunk_text

logger = logging.getLogger(__name__)

# =====================
# Initialize Clients
# =====================

class RAGService:
    """
    Service for Retrieval Augmented Generation using Qdrant and Google Gemini API.
    """
    
    _qdrant_client: Optional[QdrantClient] = None
    _initialized = False
    
    @classmethod
    def initialize(cls) -> None:
        """
        Initialize Qdrant client and Google Gemini API.
        Call once at application startup.
        """
        if cls._initialized:
            logger.warning("RAGService already initialized")
            return
        
        try:
            # Initialize Qdrant client
            cls._qdrant_client = QdrantClient(url=settings.QDRANT_URL)
            
            # OLD: Initialize Google Generative AI (Gemini)
            # cls._client = genai.Client(api_key=settings.GOOGLE_API_KEY)
            
            # NEW: Initialize Vertex AI with service account credentials
            import os
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = settings.GOOGLE_APPLICATION_CREDENTIALS
            
            vertexai.init(
                project=settings.GCP_PROJECT_ID,
                location=settings.GCP_LOCATION
            )
            cls._embedding_model = TextEmbeddingModel.from_pretrained(settings.EMBEDDING_MODEL)
            cls._generative_model = GenerativeModel(settings.GEMINI_MODEL)

            cls._initialized = True
            logger.info("RAGService initialized (Qdrant + Vertex AI)")

            # Ensure Qdrant collection exists
            cls._ensure_collection_exists()

        except Exception as e:
            logger.error(f'Error initializing RAGService: {e}')
            raise

    @classmethod
    def _ensure_collection_exists(cls) -> None:
        """
        Ensure Qdrant collection exists. Create if not.
        """
        try:
            # Try to get collection info
            cls._qdrant_client.get_collection(settings.QDRANT_COLLECTION_NAME)
            logger.info(f"Collection '{settings.QDRANT_COLLECTION_NAME}' exists")
        
        except Exception:
            # Collection doesn't exist, creating collection
            try:
                cls._qdrant_client.create_collection(
                    collection_name=settings.QDRANT_COLLECTION_NAME,
                    vectors_config=VectorParams(
                        size=settings.QDRANT_VECTOR_SIZE,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Collection '{settings.QDRANT_COLLECTION_NAME}' created")
            except Exception as e:
                logger.error(f"Failed to create collection: {e}")
                raise

    @classmethod
    def generate_embeddings(cls, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts using Google Gemini API.
        
        Args:
            texts: List of text strings to embed
        
        Returns:
            List of embedding vectors
        """
        try:
            # OLD: Using genai API
            # embeddings = []
            # for text in texts:
            #     result = cls._client.models.embed_content(
            #         model=settings.EMBEDDING_MODEL,
            #         contents=[text],
            #         config = types.EmbedContentConfig(output_dimensionality=768)
            #     )
            #     embeddings.append(result.embeddings[0].values)
            
            # NEW: Using Vertex AI
            embeddings = []
            for text in texts:
                result = cls._embedding_model.get_embeddings([text])
                embeddings.append(result[0].values)

            logger.info(f"Generated {len(embeddings)} embeddings using {settings.EMBEDDING_MODEL} (Vertex AI)")
            return embeddings
        
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise

    @classmethod
    def upsert_documents_to_qdrant(
        cls,
        project_id: int,
        document_id: int,
        chunks: List[str],
        filename: str,
        organization_id: Optional[int] = None
    ) -> None:
        """
        Chunk documents, generate embeddings, and upsert to Qdrant.
        Payload includes project_id for filtering in search (multi-tenant isolation).
        
        Args:
            project_id: ID of project that owns the document
            document_id: ID of the document record in Oracle
            chunks: List of text chunks from the document
            filename: Original filename
            organization_id: ID of organization (optional, for backward compatibility)
        """
        try:
            # Generate embeddings for all chunks
            embeddings = cls.generate_embeddings(chunks)

            # Create points for Qdrant with payload containing project_id
            points = []
            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                point_id = document_id * 10000 + idx  # Unique point ID
                
                payload = {
                    "project_id": project_id,
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": idx,
                    "text": chunk,
                }
                
                # Add organization_id if provided (for backward compatibility)
                if organization_id is not None:
                    payload["organization_id"] = organization_id
                
                point = PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload=payload
                )
                points.append(point)

            # Upsert to Qdrant
            cls._qdrant_client.upsert(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                points=points
            )
            
            logger.info(
                f"Upserted {len(points)} chunks for document {document_id} "
                f"(project {project_id})"
            )

        except Exception as e:
            logger.error(f"Error upserting to Qdrant: {e}")
            raise

    @classmethod
    def search_documents(
        cls,
        query: str,
        project_id: int,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search Qdrant for documents relevant to query, filtered by project_id.
        
        Args:
            query: Search query text
            project_id: Project ID to filter by (crucial for multi-tenant isolation)
            top_k: Number of top results to return
        
        Returns:
            List of search results with text and metadata
        """
        try:
            # Generate embedding for query
            query_embedding = cls.generate_embeddings([query])[0]
            
            # Search Qdrant with project_id filter
            from qdrant_client.models import Filter, FieldCondition, MatchValue

            # Use query_points for searching
            results = cls._qdrant_client.query_points(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                query=query_embedding,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="project_id",
                            match=MatchValue(value=project_id)
                        )
                    ]
                ),
                limit=top_k,
                with_payload=True
            ).points

            # Extract relevant information
            documents = []
            for result in results:
                documents.append({
                    "text": result.payload.get("text", ""),
                    "filename": result.payload.get("filename", ""),
                    "score": result.score,
                })
            
            logger.info(f"Found {len(documents)} relevant documents for project {project_id}")
            return documents
        
        except Exception as e:
            logger.error(f"Error searching Qdrant: {e}")
            raise

    @classmethod
    def generate_answer(
        cls,
        query: str,
        context_documents: List[Dict[str, Any]]
    ) -> str:
        """
        Generate answer using Google Gemini API with context from documents.
        
        Args:
            query: User query
            context_documents: List of relevant documents from search
        
        Returns:
            Generated answer from Gemini
        """
        try:
            # Build context string
            context = "\n".join([
                f"Document: {doc['filename']}\n{doc['text']}"
                for doc in context_documents
            ])
            
            # Create prompt
            prompt = f"""You are a helpful assistant. Answer the following question based on the provided context.

            Context:
            {context}
            
            Question: {query}
            Answer:"""
            
            # OLD: Call Gemini model via genai API
            # response = cls._client.models.generate_content(
            #     model=settings.GEMINI_MODEL,
            #     contents=prompt
            # )
            # answer = response.text
            
            # NEW: Call Gemini model via Vertex AI with streaming
            responses = cls._generative_model.generate_content(
                prompt,
                stream=True  # Enable streaming
            )
            
            # Collect streamed chunks
            answer = ""
            for response in responses:
                answer += response.text
            
            logger.info("Answer generated from Vertex AI (streamed)")
            return answer
        
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            raise

    @classmethod
    def process_and_ingest_document(
        cls,
        file_path: str,
        project_id: int,
        document_id: int,
        filename: str,
        organization_id: Optional[int] = None
    ) -> None:
        """
        End-to-end document processing: extract -> chunk -> embed -> upsert.
        
        Args:
            file_path: Path to uploaded file
            project_id: ID of project that owns the document
            document_id: Document record ID in Oracle
            filename: Original filename
            organization_id: ID of organization (optional, for backward compatibility)
        """
        try:
            logger.info(f"Processing document: {filename} (project {project_id})")
            
            # Extract text
            text = extract_text(file_path)
            logger.info(f"Extracted {len(text)} characters from {filename}")
            
            # Chunk text
            chunks = chunk_text(text, chunk_size=500, overlap=100)
            
            # Upsert to Qdrant
            cls.upsert_documents_to_qdrant(project_id, document_id, chunks, filename, organization_id)
            
            logger.info(f"Document {document_id} fully processed and ingested for project {project_id}")
        
        except Exception as e:
            logger.error(f"Error processing document {filename}: {e}")
            raise

    @classmethod
    def delete_document(cls, document_id: int, project_id: int) -> None:
        """
        Delete all document chunks from Qdrant collection.
        
        Args:
            document_id: Document ID to delete
            project_id: Project ID for filtering
        """
        try:
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            # Delete points that match both document_id and project_id
            cls._qdrant_client.delete(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        ),
                        FieldCondition(
                            key="project_id",
                            match=MatchValue(value=project_id)
                        )
                    ]
                )
            )
            
            logger.info(f"Deleted embeddings for document {document_id} from project {project_id} from Qdrant")
        
        except Exception as e:
            logger.error(f"Error deleting document from Qdrant: {e}")
            raise