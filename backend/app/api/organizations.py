"""
Organization Management API Endpoints.
Handles organization CRUD operations.
Organizations are now independent entities that can be associated with projects.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from app.models.user import (
    OrganizationResponse,
    OrganizationCreateRequest,
    OrganizationUpdateRequest,
    ProjectResponse,
    UserDB,
    OrganizationDB,
)
from app.api.deps import (
    get_current_user,
    get_organization_by_id,
    get_organization_by_name,
    get_projects_by_organization,
)
from app.core.database import OracleDatabase
from typing import List
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post(
    "/",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new organization",
    description="Create a new organization"
)
async def create_organization(
    request: OrganizationCreateRequest,
    current_user: UserDB = Depends(get_current_user)
) -> OrganizationResponse:
    """
    Create a new organization.
    
    - **name**: Organization name (required, must be unique)
    
    Returns created organization details.
    """
    # Check if organization with same name already exists
    existing_org = await get_organization_by_name(request.name)
    if existing_org is not None:
        logger.warning(f"Organization creation attempt with existing name: {request.name}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Organization name already exists"
        )
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Get next organization ID
        cursor.execute("SELECT app_organizations_seq.NEXTVAL FROM dual")
        org_id = cursor.fetchone()[0]
        
        # Insert organization
        cursor.execute(
            """
            INSERT INTO app_organizations_all (org_id, name, creation_date)
            VALUES (:1, :2, CURRENT_TIMESTAMP)
            """,
            [org_id, request.name]
        )
        
        # Assign creator to organization with Owner role
        cursor.execute(
            """
            INSERT INTO user_organizations_all (org_id, user_id, assigned_date, role)
            VALUES (:1, :2, CURRENT_TIMESTAMP, 'Owner')
            """,
            [org_id, current_user.id]
        )
        
        conn.commit()
        cursor.close()
        
        logger.info(
            f"Organization created: {request.name} (ID: {org_id}) by user {current_user.id}"
        )
        
        # Fetch and return created organization
        organization = await get_organization_by_id(org_id)
        return OrganizationResponse(
            id=organization.id,
            name=organization.name,
            creation_date=organization.creation_date
        )
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error creating organization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create organization"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/",
    response_model=List[OrganizationResponse],
    summary="List all organizations",
    description="Get all organizations in the system"
)
async def list_organizations(
    current_user: UserDB = Depends(get_current_user)
) -> List[OrganizationResponse]:
    """
    List all organizations.
    
    Returns:
        List of all organizations
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT org_id, name, creation_date
            FROM app_organizations_all
            ORDER BY creation_date DESC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        
        organizations = [
            OrganizationResponse(
                id=row[0],
                name=row[1],
                creation_date=row[2]
            )
            for row in rows
        ]
        
        logger.info(f"User {current_user.id} retrieved {len(organizations)} organizations")
        
        return organizations
        
    except Exception as e:
        logger.error(f"Error fetching organizations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch organizations"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Get organization by ID",
    description="Get a specific organization by its ID"
)
async def get_organization(
    org_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> OrganizationResponse:
    """
    Get organization details by ID.
    
    Args:
        org_id: Organization ID to fetch
    
    Returns:
        Organization information
    
    Raises:
        HTTPException (404): Organization not found
    """
    organization = await get_organization_by_id(org_id)
    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    return OrganizationResponse(
        id=organization.id,
        name=organization.name,
        creation_date=organization.creation_date
    )


@router.put(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Update organization",
    description="Update organization information"
)
async def update_organization(
    org_id: int,
    request: OrganizationUpdateRequest,
    current_user: UserDB = Depends(get_current_user)
) -> OrganizationResponse:
    """
    Update organization information.
    
    Args:
        org_id: Organization ID to update
        request: Organization update data
    
    Returns:
        Updated organization information
    
    Raises:
        HTTPException (404): Organization not found
        HTTPException (409): Organization name already exists
    """
    # Verify organization exists
    organization = await get_organization_by_id(org_id)
    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check if new name conflicts with existing organization
    if request.name:
        existing_org = await get_organization_by_name(request.name)
        if existing_org and existing_org.id != org_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Organization name already exists"
            )
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Update organization name if provided
        if request.name:
            cursor.execute(
                "UPDATE app_organizations_all SET name = :1 WHERE org_id = :2",
                [request.name, org_id]
            )
        
        conn.commit()
        cursor.close()
        
        logger.info(f"Organization {org_id} updated by user {current_user.id}")
        
        # Fetch and return updated organization
        updated_org = await get_organization_by_id(org_id)
        return OrganizationResponse(
            id=updated_org.id,
            name=updated_org.name,
            creation_date=updated_org.creation_date
        )
        
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        logger.error(f"Error updating organization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update organization"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.delete(
    "/{org_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete organization",
    description="Delete an organization (only if no projects are associated)"
)
async def delete_organization(
    org_id: int,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Delete an organization.
    
    Only allows deletion if no projects are associated with the organization.
    
    Args:
        org_id: Organization ID to delete
    
    Raises:
        HTTPException (404): Organization not found
        HTTPException (409): Organization has associated projects
    """
    # Verify organization exists
    organization = await get_organization_by_id(org_id)
    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check if organization has projects
    projects = await get_projects_by_organization(org_id)
    if len(projects) > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete organization with {len(projects)} associated projects"
        )
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Delete organization
        cursor.execute(
            "DELETE FROM app_organizations_all WHERE org_id = :1",
            [org_id]
        )
        
        conn.commit()
        cursor.close()
        
        logger.info(f"Organization {org_id} deleted by user {current_user.id}")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error deleting organization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete organization"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/{user_id}",
    response_model=List[OrganizationResponse],
    summary="Get organizations by user ID",
    description="Get all organizations that a user is assigned to"
)
async def get_user_organizations(
    user_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> List[OrganizationResponse]:
    """
    Get all organizations for a specific user.
    
    Args:
        user_id: User ID to fetch organizations for
    
    Returns:
        List of organizations the user is assigned to
    
    Raises:
        HTTPException (404): User not found
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT o.org_id, o.name, o.creation_date, uo.role
            FROM app_organizations_all o
            INNER JOIN user_organizations_all uo ON o.org_id = uo.org_id
            WHERE uo.user_id = :1
            ORDER BY uo.assigned_date DESC
            """,
            [user_id]
        )
        rows = cursor.fetchall()
        cursor.close()
        
        organizations = [
            OrganizationResponse(
                id=row[0],
                name=row[1],
                creation_date=row[2]
            )
            for row in rows
        ]
        
        logger.info(f"Retrieved {len(organizations)} organizations for user {current_user.user_id}")
        
        return organizations
        
    except Exception as e:
        logger.error(f"Error fetching user organizations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch user organizations"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/{org_id}/projects",
    response_model=List[ProjectResponse],
    summary="Get organization projects",
    description="Get all projects belonging to an organization"
)
async def get_organization_projects(
    org_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> List[ProjectResponse]:
    """
    Get all projects for an organization.
    
    Args:
        org_id: Organization ID
    
    Returns:
        List of projects in the organization
    
    Raises:
        HTTPException (404): Organization not found
    """
    # Verify organization exists
    organization = await get_organization_by_id(org_id)
    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    projects = await get_projects_by_organization(org_id)
    
    logger.info(f"Retrieved {len(projects)} projects for organization {org_id}")
    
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
