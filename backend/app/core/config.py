'''
Configuration settings for the app
Uses Pydantic BaseSettings for environment-based configuration.
'''

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache

class Settings(BaseSettings):
    '''
    Application settings loaded from environment variables.
    '''

    # ============== JWT & Security ==============
    JWT_SECRET: str = Field(
        ..., 
        description="Secret Key for JWT token signing"
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="Algorithm used for token signing"
    )
    JWT_EXPIRATION_HOURS: int = Field(
        default=24,
        description="JWT expiration time in hours"
    )

    # ============== Oracle DB ==============
    DB_USER: str = Field(
        ...,
        description="DB username"
    )
    DB_PASSWORD: str = Field(
        ...,
        description="DB password"
    )
    # DSN: str = Field(
    #     ...,
    #     description='Data source name'
    # )
    CONNECTION_STRING: str = Field(
        ...,
        description="Oracle DB connection string."
    )
    MIN_POOL: int = Field(
        default=2,
        description="Minimum number of connections in the pool"
    )
    MAX_POOL: int = Field(
        default=5,
        description="Maximum number of connections in the pool"
    )

    # ============= Oracle AI Vector Search =============
    VECTOR_SIZE: int = Field(
        default=768,
        description="Embedding vector dimension (must match the embedding model output)"
    )

    # ============ LLM Provider Selection ============
    USE_VERTEX_AI: bool = Field(
        default=True,
        description="If True, use Vertex AI for embeddings and generation. "
                    "If False, use Google GenAI SDK with GOOGLE_API_KEY."
    )

    # ============ Vertex AI ============="
    GCP_PROJECT_ID: str = Field(
        ...,
        description="Google Cloud Project ID for Vertex AI"
    )
    GCP_LOCATION: str = Field(
        default="us-central1",
        description="Google Cloud location/region for Vertex AI"
    )
    GOOGLE_APPLICATION_CREDENTIALS: str = Field(
        ...,
        description="Path to GCP service account JSON key file for Vertex AI authentication"
    )

    # ============ Google Generative AI (Gemini) ============
    GOOGLE_API_KEY: str = Field(
        default="",
        description="Google GenAI API Key — required when USE_VERTEX_AI=False"
    )
    GEMINI_MODEL: str = Field(
        default="gemini-2.5-flash",
        description="Gemini model name for Vertex AI"
    )
    EMBEDDING_MODEL: str = Field(
        default="text-embedding-004",
        description="Embedding model name (Vertex AI or Google GenAI)"
    )

    # =========== Storage =============
    UPLOAD_DIR: str = Field(
        default="./project_data",
        description="Directory for storing uploaded files"
    )

    # =========== Application Settings ===========
    APP_NAME: str = Field(
        default="Support Agent MVP",
        description="Application name"
    )
    APP_VERSION: str = Field(
        default="0.1.0",
        description="Application version"
    )
    DEBUG: bool = Field(
        default=False,
        description="Debug mode flag"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    """
    Cached settings instance. Loads once and reuses.
    This ensures consistent configuration throughout the application.
    """
    return Settings()

# Singleton settings instance
settings = get_settings()