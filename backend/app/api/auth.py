"""
Authentication API endpoints.
Handles user registration and login (token generation).
"""

from fastapi import APIRouter, HTTPException, status, Form
from app.models.user import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    UserResponse,
    UserRegisterResponse,
)
from app.core.security import hash_password, verify_password, create_access_token
from app.core.database import OracleDatabase
from app.api.deps import get_user_by_email, get_organization_by_user_id
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with email and password."
)
async def register(request: UserRegisterRequest) -> UserRegisterResponse:
    """
    Register a new user.
    
    - **email**: Must be unique and valid format
    - **password**: Minimum 8 characters
    
    Returns created user details and success message.
    """
    # Check if user already exists
    existing_user = await get_user_by_email(request.email)
    if existing_user is not None:
        logger.warning(f"Registration attempt with existing email: {request.email}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )
    
    # Hash password
    hashed_password = hash_password(request.password)
    
    # Insert into Oracle database with transaction
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()

        # Get next user ID from sequence
        cursor.execute("SELECT app_users_seq.NEXTVAL FROM dual")
        user_id = cursor.fetchone()[0]

        # Insert user record
        cursor.execute(
            """
            INSERT INTO app_users_all (user_id, email, first_name, last_name, password, creation_date, last_login, start_date, end_date)
            VALUES (:1, :2, :3, :4, :5, CURRENT_TIMESTAMP, NULL, CURRENT_TIMESTAMP, NULL)
            """,
            [user_id, request.email, request.first_name, request.last_name, hashed_password]
        )
        conn.commit()
        cursor.close()

        logger.info(f"User registered successfully: {request.email} (ID: {user_id})")
        
        # Fetch created user
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, email, first_name, last_name, creation_date, last_login FROM app_users_all WHERE user_id = :1",
            [user_id]
        )
        user_row = cursor.fetchone()
        cursor.close()

        user = UserResponse(
            id=user_row[0],
            email=user_row[1],
            first_name=user_row[2],
            last_name=user_row[3],
            creation_date=user_row[4],
            last_login=user_row[5]
        )

        return UserRegisterResponse(
            message="User registered successfully",
            user=user
        )
    
    except Exception as e:
        conn.rollback()
        logger.error(f"Error during user registration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register user"
        )
    
    finally:
        OracleDatabase.release_connection(conn)

@router.post(
    "/token",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Get access token",
    description="Login with email and password to receive JWT access token"
)
async def login(
    username: str = Form(..., description="Email address"),
    password: str = Form(..., description="User password")
) -> TokenResponse:
    """
    Login and get JWT access token with user details.
    
    OAuth2 PasswordFlow compatible endpoint.
    Accepts form-encoded or JSON data.
    
    - **username**: Email address (treated as username in OAuth2)
    - **password**: User password
    
    Returns JWT token, expiration time, and user details.
    """
    # Fetch user by email
    user = await get_user_by_email(username)
    if user is None:
        logger.warning(f"Login attempt with non-existent email: {username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(password, user.hashed_password):
        logger.warning(f"Login attempt with wrong password for: {username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create JWT token
    token, expires_at = create_access_token(data={"sub": str(user.id)})
    
    # Calculate expiration in seconds
    from datetime import datetime, timezone
    expires_in = int((expires_at - datetime.now(timezone.utc)).total_seconds())

    # Build user response
    user_response = UserResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        creation_date=user.creation_date,
        last_login=user.last_login
    )
    
    logger.info(f"User logged in successfully: {username} (ID: {user.id})")
    
    organizations = await get_organization_by_user_id(user.id)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=user_response,
        organizations=organizations
    )