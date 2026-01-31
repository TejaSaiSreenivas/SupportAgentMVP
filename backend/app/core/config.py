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
    DSN: str = Field(
        ...,
        description='Data source name'
    )
    MIN_POOL: int = Field(
        default=2,
        description="Minimum number of connections in the pool"
    )
    MAX_POOL: int = Field(
        default=5,
        description="Maximum number of connections in the pool"
    )

    # ============= Qdrant Vector Database =============
    QDRANT_URL: str = Field(
        default="http://localhost:6333",
        description="Qdrant vector database URL"
    )
    QDRANT_COLLECTION_NAME: str = Field(
        default="documents",
        description="Qdrant collection name for document embeddings"
    )
    QDRANT_VECTOR_SIZE: int = Field(
        default=768,
        description="Vector embedding dimension size"
    )

    # ============ Vertex AI =============


    # ============ Google Generative AI (Gemini via API Key) ============
    GOOGLE_API_KEY: str = Field(
        ...,
        description="Google Generative AI API Key for Gemini"
    )
    GEMINI_MODEL: str = Field(
        default="gemini-2.5-flash",
        description="Gemini model name"
    )
    EMBEDDING_MODEL: str = Field(
        default="gemini-embedding-001",
        description="Google Gemini embedding model"
    )

    # =========== MCP (Model Context Protocol) - Oracle SQLcl Server ===========
    MCP_ORACLE_COMMAND: str = Field(
        default="npx",
        description="Command to run Oracle MCP server (usually 'npx' or 'node')"
    )
    MCP_ORACLE_ARGS: list = Field(
        default=["-y", "@modelcontextprotocol/server-sqlcl"],
        description="Arguments for Oracle MCP server command"
    )
    MCP_ORACLE_CONNECTION: str = Field(
        default="",
        description="Default Oracle database connection name for MCP"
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