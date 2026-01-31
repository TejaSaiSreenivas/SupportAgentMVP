"""
User Management API Endpoints.
Handles user CRUD operations and user-specific queries.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from app.models.user import (
    UserResponse,
    UserDB,
    ProjectResponse,
)
from app.api.deps import (
    get_current_user,
    get_user_by_id,
    get_user_projects,
)
from app.core.database import OracleDatabase
from typing import List
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Get the authenticated user's profile information"
)
async def get_current_user_profile(
    current_user: UserDB = Depends(get_current_user)
) -> UserResponse:
    """
    Get current authenticated user's profile.
    
    Returns:
        User profile information
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        creation_date=current_user.creation_date,
        last_login=current_user.last_login
    )


@router.get(
    "/me/projects",
    response_model=List[ProjectResponse],
    summary="Get current user's projects",
    description="Get all projects assigned to the authenticated user"
)
async def get_my_projects(
    current_user: UserDB = Depends(get_current_user)
) -> List[ProjectResponse]:
    """
    Get all projects assigned to the current user.
    
    Returns:
        List of projects the user is assigned to
    """
    projects = await get_user_projects(current_user.id)
    return [
        ProjectResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            organization_id=p.organization_id,
            creation_date=p.creation_date,
            start_date=p.start_date,
            end_date=p.end_date,
            is_active=p.is_active
        )
        for p in projects
    ]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
    description="Get a specific user's profile by their ID"
)
async def get_user(
    user_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> UserResponse:
    """
    Get a user's profile by ID.
    
    Args:
        user_id: User ID to fetch
    
    Returns:
        User profile information
    
    Raises:
        HTTPException (404): User not found
    """
    # Fetch the requested user
    user = await get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        creation_date=user.creation_date,
        last_login=user.last_login
    )


@router.get(
    "/",
    response_model=List[UserResponse],
    summary="Get all users",
    description="Get all users in the system"
)
async def get_all_users(
    current_user: UserDB = Depends(get_current_user)
) -> List[UserResponse]:
    """
    Get all users in the system.
    
    Returns:
        List of all users
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT user_id, email, first_name, last_name, creation_date, last_login
            FROM app_users_all
            ORDER BY creation_date DESC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        
        users = [
            UserResponse(
                id=row[0],
                email=row[1],
                first_name=row[2],
                last_name=row[3],
                creation_date=row[4],
                last_login=row[5]
            )
            for row in rows
        ]
        
        logger.info(f"User {current_user.id} retrieved {len(users)} users")
        
        return users
        
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch users"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/{user_id}/projects",
    response_model=List[ProjectResponse],
    summary="Get user's projects",
    description="Get all projects assigned to a specific user"
)
async def get_user_projects_by_id(
    user_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> List[ProjectResponse]:
    """
    Get all projects assigned to a specific user.
    
    Args:
        user_id: User ID to fetch projects for
    
    Returns:
        List of projects the user is assigned to
    
    Raises:
        HTTPException (404): User not found
    """
    # Verify user exists
    user = await get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Fetch user's projects
    projects = await get_user_projects(user_id)
    return [
        ProjectResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            organization_id=p.organization_id,
            creation_date=p.creation_date,
            start_date=p.start_date,
            end_date=p.end_date,
            is_active=p.is_active
        )
        for p in projects
    ]
