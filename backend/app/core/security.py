'''
Security utilities for password hashing and JWT token management.
Uses passlib (bcrypt) for password hashing and python-jose for JWT.
'''

from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Tuple
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Configure bcrypt context for password hashing
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12
)

# ============== Password Hashing ==============

def hash_password(password: str) -> str:
    '''
    Hash a plain-text password using bcrypt.
    
    Args:
        password: Plain-text password to hash
    
    Returns:
        Hashed password string
    '''
    pwd_bytes = password.encode('utf-8') 
    
    if len(pwd_bytes) > 72:
        raise ValueError(
            f"\n\n!!! CAUGHT THE CULPRIT !!!\n"
            f"Expected: 'Test@123' (8 bytes)\n"
            f"Received Length: {len(pwd_bytes)} bytes\n"
            f"Received Content (Repr): {repr(password)}\n"
            f"Received Hex: {pwd_bytes.hex()}\n"
        )
    return pwd_context.hash(password[:72])

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain-text password against a hashed password.
    
    Args:
        plain_password: Plain-text password to verify
        hashed_password: Hashed password from database
    
    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)

# ============== JWT Token Management ==============

def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> Tuple[str, datetime]:
    """
    Create a JWT access token.
    
    Args:
        data: Dictionary of claims to encode (typically {"sub": user_id})
        expires_delta: Custom expiration delta. If None, uses JWT_EXPIRATION_HOURS from config
    
    Returns:
        Tuple of (token_string, expiration_datetime)
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            hours=settings.JWT_EXPIRATION_HOURS
        )

    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt, expire

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify and decode a JWT token.
    
    Args:
        token: JWT token string to verify
    
    Returns:
        Dictionary of token claims if valid, None if invalid
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError as e:
        logger.debug(f"JWT verification failed: {e}")
        return None


def extract_user_id_from_token(token: str) -> Optional[int]:
    """
    Extract user_id from a JWT token.
    
    Args:
        token: JWT token string
    
    Returns:
        User ID if valid, None if invalid
    """
    payload = verify_token(token)
    if payload is None:
        return None
    
    user_id = payload.get("sub")
    if user_id is None:
        return None
    
    try:
        return int(user_id)
    except (ValueError, TypeError):
        return None
