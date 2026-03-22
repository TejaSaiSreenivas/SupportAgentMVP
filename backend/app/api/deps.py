"""
Dependency injection for FastAPI routes.
Defines common dependencies used across multiple API endpoints.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import extract_user_id_from_token
from app.core.database import OracleDatabase
from app.models.user import UserDB, OrganizationDB, ProjectDB
from typing import Optional, Tuple, List
import logging

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme for FastAPI
security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> UserDB:
    """
    Dependency to extract and validate the current authenticated user.
    
    Validates the JWT token and confirms the user exists in Oracle database.
    Use this as a dependency in protected routes: `@app.get("/protected", dependencies=[Depends(get_current_user)])`
    
    Args:
        credentials: HTTP Bearer token from Authorization header
    
    Returns:
        UserDB object of authenticated user
    
    Raises:
        HTTPException (401): Invalid or expired token
        HTTPException (404): User not found in database
    """
    token = credentials.credentials
    
    # Extract user_id from token
    user_id = extract_user_id_from_token(token)
    if user_id is None:
        logger.warning("Invalid JWT token attempted")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Fetch user from Oracle database
    try:
        user = await get_user_by_id(user_id)
        if user is None:
            logger.warning(f"User {user_id} not found in database")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return user
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error",
        )

async def get_user_by_id(user_id: int) -> Optional[UserDB]:
    """
    Fetch a user from Oracle by ID.
    
    Args:
        user_id: User ID to fetch
    
    Returns:
        UserDB object if found, None otherwise
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, email, first_name, last_name, password, creation_date, last_login " \
            "FROM app_users_all WHERE user_id = :1",
            [user_id]
        )
        row = cursor.fetchone()
        cursor.close()
        
        if row is None:
            return None
        
        return UserDB(
            id=row[0],
            email=row[1],
            first_name=row[2],
            last_name=row[3],
            hashed_password=row[4],
            creation_date=row[5],
            last_login=row[6]
        )
    finally:
        OracleDatabase.release_connection(conn)

async def get_user_by_email(email: str) -> Optional[UserDB]:
    """
    Fetch a user from Oracle by email.
    
    Args:
        email: Email address to look up
    
    Returns:
        UserDB object if found, None otherwise
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT user_id, email, first_name, last_name, password, creation_date, last_login " \
            "FROM app_users_all WHERE email = :1",
            [email]
        )
        row = cursor.fetchone()
        cursor.close()
        
        if row is None:
            return None
        
        return UserDB(
            id=row[0],
            email=row[1],
            first_name=row[2],
            last_name=row[3],
            hashed_password=row[4],
            creation_date=row[5],
            last_login=row[6]
        )
    finally:
        OracleDatabase.release_connection(conn)


async def get_organization_by_user_id(user_id: int) -> List[OrganizationDB]:
    """
    Fetch all organizations assigned to a user.
    
    Args:
        user_id: User ID
    
    Returns:
        List of OrganizationDB objects
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT o.org_id, o.name, o.creation_date
            FROM app_organizations_all o
            INNER JOIN usr_orgs_all uo ON o.org_id = uo.org_id
            WHERE uo.user_id = :1
            ORDER BY uo.assigned_date DESC
            """,
            [user_id]
        )
        rows = cursor.fetchall()
        cursor.close()
        
        return [
            OrganizationDB(
                id=row[0],
                name=row[1],
                creation_date=row[2]
            )
            for row in rows
        ]
    finally:
        OracleDatabase.release_connection(conn)

async def get_organization_by_id(org_id: int) -> Optional[OrganizationDB]:
    """
    Fetch an organization from Oracle by ID.
    
    Args:
        org_id: Organization ID to fetch
    
    Returns:
        OrganizationDB object if found, None otherwise
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT org_id, name, creation_date FROM app_organizations_all WHERE org_id = :1",
            [org_id]
        )
        row = cursor.fetchone()
        cursor.close()
        
        if row is None:
            return None
        
        return OrganizationDB(
            id=row[0],
            name=row[1],
            creation_date=row[2]
        )
    finally:
        OracleDatabase.release_connection(conn)


async def get_organization_by_name(name: str) -> Optional[OrganizationDB]:
    """
    Fetch an organization from Oracle by name.
    
    Args:
        name: Organization name to look up
    
    Returns:
        OrganizationDB object if found, None otherwise
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT org_id, name, creation_date FROM app_organizations_all WHERE LOWER(name) = LOWER(:1)",
            [name]
        )
        row = cursor.fetchone()
        cursor.close()
        
        if row is None:
            return None
        
        return OrganizationDB(
            id=row[0],
            name=row[1],
            creation_date=row[2]
        )
    finally:
        OracleDatabase.release_connection(conn)


# ============= Project-Related Dependencies =============

async def get_project_by_id(project_id: int) -> Optional[ProjectDB]:
    """
    Fetch a project from Oracle by ID.
    
    Args:
        project_id: Project ID to fetch
    
    Returns:
        ProjectDB object if found, None otherwise
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT project_id, name, description, organization_id, creation_date, 
                   start_date, end_date, is_active
            FROM app_projects_all 
            WHERE project_id = :1
            """,
            [project_id]
        )
        row = cursor.fetchone()
        cursor.close()
        
        if row is None:
            return None
        
        return ProjectDB(
            id=row[0],
            name=row[1],
            description=row[2],
            organization_id=row[3],
            creation_date=row[4],
            start_date=row[5],
            end_date=row[6],
            is_active=bool(row[7])
        )
    finally:
        OracleDatabase.release_connection(conn)


async def get_projects_by_organization(org_id: int) -> List[ProjectDB]:
    """
    Fetch all projects for an organization.
    
    Args:
        org_id: Organization ID
    
    Returns:
        List of ProjectDB objects
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT project_id, name, description, organization_id, creation_date,
                   start_date, end_date, is_active
            FROM app_projects_all 
            WHERE organization_id = :1
            ORDER BY creation_date DESC
            """,
            [org_id]
        )
        rows = cursor.fetchall()
        cursor.close()
        
        return [
            ProjectDB(
                id=row[0],
                name=row[1],
                description=row[2],
                organization_id=row[3],
                creation_date=row[4],
                start_date=row[5],
                end_date=row[6],
                is_active=bool(row[7])
            )
            for row in rows
        ]
    finally:
        OracleDatabase.release_connection(conn)


async def get_user_projects(user_id: int) -> List[ProjectDB]:
    """
    Fetch all projects assigned to a user.
    
    Args:
        user_id: User ID
    
    Returns:
        List of ProjectDB objects the user is assigned to
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.project_id, p.name, p.description, p.organization_id, p.creation_date,
                   p.start_date, p.end_date, p.is_active
            FROM app_projects_all p
            INNER JOIN usr_projects_all up ON p.project_id = up.project_id
            WHERE up.user_id = :1
            ORDER BY up.assigned_date DESC
            """,
            [user_id]
        )
        rows = cursor.fetchall()
        cursor.close()
        
        return [
            ProjectDB(
                id=row[0],
                name=row[1],
                description=row[2],
                organization_id=row[3],
                creation_date=row[4],
                start_date=row[5],
                end_date=row[6],
                is_active=bool(row[7])
            )
            for row in rows
        ]
    finally:
        OracleDatabase.release_connection(conn)


async def verify_user_has_project_access(
    user_id: int, 
    project_id: int
) -> bool:
    """
    Verify if a user has access to a specific project.
    
    Args:
        user_id: User ID
        project_id: Project ID
    
    Returns:
        True if user has access, False otherwise
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT COUNT(*) 
            FROM usr_projects_all 
            WHERE user_id = :1 AND project_id = :2
            """,
            [user_id, project_id]
        )
        count = cursor.fetchone()[0]
        cursor.close()
        
        return count > 0
    finally:
        OracleDatabase.release_connection(conn)


async def get_current_user_with_projects(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Tuple[UserDB, List[ProjectDB]]:
    """
    Dependency to get current user along with their assigned projects.
    
    Args:
        credentials: HTTP Bearer token
    
    Returns:
        Tuple of (UserDB, List[ProjectDB])
    
    Raises:
        HTTPException (401): Invalid token
        HTTPException (404): User not found
    """
    user = await get_current_user(credentials)
    projects = await get_user_projects(user.id)
    return user, projects


async def verify_project_access(
    project_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> ProjectDB:
    """
    Dependency to verify user has access to a project.
    
    Args:
        project_id: Project ID to verify access to
        current_user: Current authenticated user
    
    Returns:
        ProjectDB if access is granted
    
    Raises:
        HTTPException (404): Project not found
        HTTPException (403): Access denied
    """
    project = await get_project_by_id(project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    has_access = await verify_user_has_project_access(current_user.id, project_id)
    if not has_access:
        logger.warning(f"User {current_user.id} attempted to access project {project_id} without permission")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this project"
        )
    
    return project
