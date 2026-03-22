"""
LLM Provider Selector Utility

Selects between Vertex AI and Google GenAI based on the USE_VERTEX_AI environment variable.

- USE_VERTEX_AI=true  → Uses Vertex AI (requires GCP credentials + project)
- USE_VERTEX_AI=false → Uses Google GenAI SDK (requires GOOGLE_API_KEY)
"""

import logging
from typing import List

from app.core.config import settings

logger = logging.getLogger(__name__)


def _init_vertex_ai() -> None:
    """Initialize Vertex AI with service account credentials."""
    import os
    import vertexai

    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS
    vertexai.init(project=settings.GCP_PROJECT_ID, location=settings.GCP_LOCATION)


# ============================================================================
# EMBEDDING GENERATION
# ============================================================================

def generate_embeddings(texts: List[str]) -> List[List[float]]:
    """
    Generate text embeddings using the configured provider.

    Args:
        texts: List of text strings to embed.

    Returns:
        List of embedding vectors (each a list of floats).
    """
    if settings.USE_VERTEX_AI:
        return _generate_embeddings_vertex(texts)
    return _generate_embeddings_genai(texts)


def _generate_embeddings_vertex(texts: List[str]) -> List[List[float]]:
    """Generate embeddings via Vertex AI TextEmbeddingModel."""
    from vertexai.language_models import TextEmbeddingModel

    _init_vertex_ai()
    model = TextEmbeddingModel.from_pretrained(settings.EMBEDDING_MODEL)

    embeddings = []
    for text in texts:
        result = model.get_embeddings([text])
        embeddings.append(result[0].values)

    logger.info(
        f"Generated {len(embeddings)} embeddings via Vertex AI ({settings.EMBEDDING_MODEL})"
    )
    return embeddings


def _generate_embeddings_genai(texts: List[str]) -> List[List[float]]:
    """Generate embeddings via Google GenAI SDK."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GOOGLE_API_KEY)

    embeddings = []
    for text in texts:
        result = client.models.embed_content(
            model=settings.EMBEDDING_MODEL,
            contents=[text],
            config=types.EmbedContentConfig(output_dimensionality=settings.VECTOR_SIZE),
        )
        embeddings.append(result.embeddings[0].values)

    logger.info(
        f"Generated {len(embeddings)} embeddings via Google GenAI ({settings.EMBEDDING_MODEL})"
    )
    return embeddings


# ============================================================================
# TEXT GENERATION
# ============================================================================

def generate_text(prompt: str) -> str:
    """
    Generate a text response from the configured LLM provider.

    Args:
        prompt: The full prompt string to send to the model.

    Returns:
        Generated text response.
    """
    if settings.USE_VERTEX_AI:
        return _generate_text_vertex(prompt)
    return _generate_text_genai(prompt)


def _generate_text_vertex(prompt: str) -> str:
    """Generate text via Vertex AI GenerativeModel (streaming)."""
    from vertexai.generative_models import GenerativeModel

    _init_vertex_ai()
    model = GenerativeModel(settings.GEMINI_MODEL)

    responses = model.generate_content(prompt, stream=True)
    answer = "".join(chunk.text for chunk in responses)

    logger.info(f"Response generated via Vertex AI ({settings.GEMINI_MODEL})")
    return answer


def _generate_text_genai(prompt: str) -> str:
    """Generate text via Google GenAI SDK."""
    from google import genai

    client = genai.Client(api_key=settings.GOOGLE_API_KEY)
    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
    )
    answer = response.text

    logger.info(f"Response generated via Google GenAI ({settings.GEMINI_MODEL})")
    return answer
