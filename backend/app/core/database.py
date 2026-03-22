'''
Oracle Database connection pool and initialization.
Uses oracledb in thick mode (oracle client installation required).
'''

import oracledb
from typing import Optional
from pathlib import Path
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Enable thick mode
# oracledb.init_oracle_client()

class OracleDatabase:
    '''
    Manages Oracle Database connection pool.
    '''

    _pool: Optional[oracledb.ConnectionPool] = None

    @classmethod
    def initialize_pool(cls):
        '''
        Initializes Oracle connection pool.
        Call this method once at application startup.
        '''

        if cls._pool is not None:
            logger.warning("Connection pool already initialized")
            return
        
        try:
            cls._pool = oracledb.create_pool(
                user=settings.DB_USER,
                password=settings.DB_PASSWORD,
                dsn=settings.CONNECTION_STRING,
                min=settings.MIN_POOL,
                max=settings.MAX_POOL,
                wallet_location="C:\\OWallet",
			    wallet_password="Gowtham@123#"
            )
            logger.info("Oracle connection pool initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Oracle connection pool: {e}")
            raise

    @classmethod
    def get_connection(cls) -> oracledb.Connection:
        '''
        Get a connection from the pool.
        Must call initialize_pool() before using this method.
        '''
        if cls._pool is None:
            raise RuntimeError(
                "Connection pool not initialized. "
                "Call OracleDatabase.initialize_pool() at application startup."
            )
        return cls._pool.acquire()
    
    @classmethod
    def release_connection(cls, conn: oracledb.Connection) -> None:
        """
        Release a connection back to the pool.
        """
        if cls._pool is not None:
            cls._pool.release(conn)
    
    @classmethod
    def close_pool(cls) -> None:
        """
        Close the connection pool.
        Call this at application shutdown.
        """
        if cls._pool is not None:
            cls._pool.close()
            cls._pool = None
            logger.info("Oracle connection pool closed")

async def init_db() -> None:
    try:
        # Ensure upload directory exists
        Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
        logger.info(f"Upload directory ready: {settings.UPLOAD_DIR}")
        
        OracleDatabase.initialize_pool()
        logger.info("Database schema initialized successfully")
    
    except Exception as e:
        logger.error(f"Database initialization error: {e}")
        raise

async def close_db() -> None:
    """
    Close database connections at application shutdown.
    """
    OracleDatabase.close_pool()
