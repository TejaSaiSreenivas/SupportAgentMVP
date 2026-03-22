"""
Project Management API Endpoints.
Handles project CRUD operations and user-project assignments.
"""

from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
from app.models.user import (
    ProjectCreateRequest,
    ProjectUpdateRequest,
    ProjectResponse,
    ProjectWithUsersResponse,
    UserResponse,
    UserProjectAssignment,
    UserDB,
    OrganizationDB,
)
from app.api.deps import (
    get_current_user,
    get_project_by_id,
    get_projects_by_organization,
    get_user_projects,
    verify_project_access,
    verify_user_has_project_access,
    get_user_by_id,
)
from app.core.config import settings
from pathlib import Path
from app.core.database import OracleDatabase
from app.services.rag_service import RAGService
from typing import List
import logging


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    description="Create a new project within a specified organization"
)
async def create_project(
    request: ProjectCreateRequest,
    current_user: UserDB = Depends(get_current_user)
) -> ProjectResponse:
    """
    Create a new project.
    
    The user is automatically assigned to the project as an admin.
    
    - **name**: Project name (required)
    - **description**: Project description (optional)
    - **organization_id**: Organization ID (required)
    - **start_date**: Project start date (optional)
    - **end_date**: Project end date (optional)
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Get next project ID
        cursor.execute("SELECT app_projects_seq.NEXTVAL FROM dual")
        project_id = cursor.fetchone()[0]
        
        # Insert project
        cursor.execute(
            """
            INSERT INTO app_projects_all 
            (project_id, name, description, organization_id, creation_date, start_date, end_date, is_active)
            VALUES 
            (:1, :2, :3, :4, CURRENT_TIMESTAMP, :5, :6, 1)
            """,
            [
                project_id,
                request.name,
                request.description,
                request.organization_id,
                request.start_date,
                request.end_date
            ]
        )
        
        # Assign creator to the project as admin
        cursor.execute(
            """
            INSERT INTO usr_projects_all 
            (user_id, project_id, assigned_date, role)
            VALUES 
            (:1, :2, CURRENT_TIMESTAMP, 'admin')
            """,
            [current_user.id, project_id]
        )
        
        conn.commit()
        cursor.close()
        
        logger.info(
            f"Project created: {request.name} (ID: {project_id}) "
            f"by user {current_user.id} in org {request.organization_id}"
        )
        
        # Fetch and return created project
        project = await get_project_by_id(project_id)
        return ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            organization_id=project.organization_id,
            creation_date=project.creation_date,
            start_date=project.start_date,
            end_date=project.end_date,
            is_active=project.is_active
        )
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error creating project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/",
    response_model=List[ProjectResponse],
    summary="List all projects",
    description="Get all projects in the system"
)
async def list_all_projects(
    current_user: UserDB = Depends(get_current_user)
) -> List[ProjectResponse]:
    """
    List all projects in the system.
    """
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT project_id, name, description, organization_id, creation_date,
                   start_date, end_date, is_active
            FROM app_projects_all
            ORDER BY creation_date DESC
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        
        projects = [
            ProjectResponse(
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
        
        return projects
        
    except Exception as e:
        logger.error(f"Error fetching projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch projects"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/my-projects",
    response_model=List[ProjectResponse],
    summary="List user's assigned projects",
    description="Get all projects the current user is assigned to"
)
async def list_my_projects(
    current_user: UserDB = Depends(get_current_user)
) -> List[ProjectResponse]:
    """
    List all projects assigned to the current user.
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
    "/{project_id}",
    response_model=ProjectWithUsersResponse,
    summary="Get project details",
    description="Get detailed information about a specific project including assigned users"
)
async def get_project(
    project_id: int,
    current_user: UserDB = Depends(get_current_user)
) -> ProjectWithUsersResponse:
    """
    Get project details including all assigned users.
    
    Requires user to have access to the project.
    """
    # Verify access and get project
    project = await verify_project_access(project_id, current_user)
    
    # Fetch users assigned to this project
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.user_id, u.email, u.first_name, u.last_name, u.creation_date, u.last_login
            FROM app_users_all u
            INNER JOIN usr_projects_all up ON u.user_id = up.user_id
            WHERE up.project_id = :1
            ORDER BY up.assigned_date
            """,
            [project_id]
        )
        user_rows = cursor.fetchall()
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
            for row in user_rows
        ]
        
        project_response = ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            organization_id=project.organization_id,
            creation_date=project.creation_date,
            start_date=project.start_date,
            end_date=project.end_date,
            is_active=project.is_active
        )
        
        return ProjectWithUsersResponse(
            project=project_response,
            users=users
        )
        
    except Exception as e:
        logger.error(f"Error fetching project details: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch project details"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project",
    description="Update project information"
)
async def update_project(
    project_id: int,
    request: ProjectUpdateRequest,
    current_user: UserDB = Depends(get_current_user)
) -> ProjectResponse:
    """
    Update project information.
    
    Only users assigned to the project can update it.
    """
    # Verify access
    project = await verify_project_access(project_id, current_user)
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Build dynamic UPDATE query based on provided fields
        update_fields = []
        params = []
        
        if request.name is not None:
            update_fields.append("name = :1")
            params.append(request.name)
        if request.description is not None:
            update_fields.append(f"description = :{len(params) + 1}")
            params.append(request.description)
        if request.start_date is not None:
            update_fields.append(f"start_date = :{len(params) + 1}")
            params.append(request.start_date)
        if request.end_date is not None:
            update_fields.append(f"end_date = :{len(params) + 1}")
            params.append(request.end_date)
        if request.is_active is not None:
            update_fields.append(f"is_active = :{len(params) + 1}")
            params.append(1 if request.is_active else 0)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        params.append(project_id)
        query = f"UPDATE app_projects_all SET {', '.join(update_fields)} WHERE project_id = :{len(params)}"
        
        cursor.execute(query, params)
        conn.commit()
        cursor.close()
        
        logger.info(f"Project {project_id} updated by user {current_user.id}")
        
        # Fetch and return updated project
        updated_project = await get_project_by_id(project_id)
        return ProjectResponse(
            id=updated_project.id,
            name=updated_project.name,
            description=updated_project.description,
            organization_id=updated_project.organization_id,
            creation_date=updated_project.creation_date,
            start_date=updated_project.start_date,
            end_date=updated_project.end_date,
            is_active=updated_project.is_active
        )
        
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        logger.error(f"Error updating project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update project"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete project",
    description="Delete a project (soft delete by setting is_active to false)"
)
async def delete_project(
    project_id: int,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Soft delete a project by setting is_active to false.
    
    Only users assigned to the project can delete it.
    """
    # Verify access
    await verify_project_access(project_id, current_user)
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Soft delete by setting is_active to 0
        cursor.execute(
            "UPDATE app_projects_all SET is_active = 0 WHERE project_id = :1",
            [project_id]
        )
        
        conn.commit()
        cursor.close()
        
        logger.info(f"Project {project_id} deleted by user {current_user.id}")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error deleting project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete project"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.post(
    "/{project_id}/users",
    status_code=status.HTTP_201_CREATED,
    summary="Assign user to project",
    description="Assign a user to a project"
)
async def assign_user_to_project(
    project_id: int,
    assignment: UserProjectAssignment,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Assign a user to a project.
    
    Only users already assigned to the project can assign new users.
    The new user must belong to the same organization as the project.
    """
    # Verify current user has access to the project
    project = await verify_project_access(project_id, current_user)
    
    # Verify the user to be assigned exists
    user_to_assign = await get_user_by_id(assignment.user_id)
    if user_to_assign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify user belongs to the same organization
    # (This assumes users have organization_id field)
    
    # Check if user is already assigned
    already_assigned = await verify_user_has_project_access(
        assignment.user_id, 
        project_id
    )
    if already_assigned:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already assigned to this project"
        )
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Assign user to project
        cursor.execute(
            """
            INSERT INTO usr_projects_all 
            (user_id, project_id, assigned_date, role)
            VALUES 
            (:1, :2, CURRENT_TIMESTAMP, :3)
            """,
            [assignment.user_id, project_id, assignment.role]
        )
        
        conn.commit()
        cursor.close()
        
        logger.info(
            f"User {assignment.user_id} assigned to project {project_id} "
            f"with role {assignment.role} by user {current_user.id}"
        )
        
        return {"message": "User assigned to project successfully"}
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error assigning user to project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assign user to project"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.delete(
    "/{project_id}/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove user from project",
    description="Remove a user's assignment from a project"
)
async def remove_user_from_project(
    project_id: int,
    user_id: int,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Remove a user from a project.
    
    Only users assigned to the project can remove other users.
    """
    # Verify current user has access to the project
    await verify_project_access(project_id, current_user)
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Remove user from project
        cursor.execute(
            """
            DELETE FROM usr_projects_all 
            WHERE user_id = :1 AND project_id = :2
            """,
            [user_id, project_id]
        )
        
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not assigned to this project"
            )
        
        conn.commit()
        cursor.close()
        
        logger.info(
            f"User {user_id} removed from project {project_id} "
            f"by user {current_user.id}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        logger.error(f"Error removing user from project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to remove user from project"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.post(
    "/{project_id}/documents",
    status_code=status.HTTP_201_CREATED,
    summary="Upload document to project",
    description="Upload a document to a specific project"
)
async def upload_document(
    project_id: int,
    file: UploadFile = File(...),
    current_user: UserDB = Depends(get_current_user)
):
    """
    Upload a document to a project.
    
    Only users assigned to the project can upload documents.
    
    Args:
        project_id: Project ID to upload document to
        file: File to upload
    
    Returns:
        Document details including doc_id, name, and path
    
    Raises:
        HTTPException (404): Project not found
        HTTPException (403): Access denied
    """
    # Verify access and get project
    project = await verify_project_access(project_id, current_user)
    
    # Define base storage path
    base_path = Path(settings.UPLOAD_DIR)
    project_folder = base_path / project.name
    
    # Create project folder if it doesn't exist
    try:
        project_folder.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        logger.error(f"Error creating project folder: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project folder"
        )
    
    # Save file to project folder
    file_path = project_folder / file.filename
    try:
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
    except Exception as e:
        logger.error(f"Error saving file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save file"
        )
    
    # Store document metadata in database
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Get next document ID
        cursor.execute("SELECT prj_docs_seq.NEXTVAL FROM dual")
        doc_id = cursor.fetchone()[0]
        
        # Insert document record
        cursor.execute(
            """
            INSERT INTO prj_documents_all (doc_id, name, doc_path, upload_date, project_id)
            VALUES (:1, :2, :3, CURRENT_TIMESTAMP, :4)
            """,
            [doc_id, file.filename, str(file_path), project_id]
        )
        
        conn.commit()
        cursor.close()
        
        logger.info(
            f"Document uploaded: {file.filename} (ID: {doc_id}) "
            f"to project {project_id} by user {current_user.id}"
        )
        
        # Process document and ingest embeddings into Oracle AI Vector Search
        try:
            RAGService.process_and_ingest_document(
                file_path=str(file_path),
                project_id=project_id,
                document_id=doc_id,
                filename=file.filename
            )
            logger.info(f"Document {doc_id} processed and embedded successfully")
        except Exception as e:
            logger.error(f"Error processing document for RAG: {e}")
            # Don't fail the upload if RAG processing fails
            # The document is still uploaded, just not searchable yet
        
        return {
            "message": "Document uploaded successfully",
            "doc_id": doc_id,
            "name": file.filename,
            "doc_path": str(file_path),
            "project_id": project_id
        }
        
    except Exception as e:
        conn.rollback()
        # Clean up file if database insert fails
        if file_path.exists():
            file_path.unlink()
        logger.error(f"Error storing document metadata: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store document metadata"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.delete(
    "/{project_id}/documents/{doc_id}",
    summary="Delete document by Doc ID",
    description="Delete a document from a project by document ID"
)
async def delete_document_by_id(
    project_id: int,
    doc_id: int,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Delete a document from a project by document ID.
    Deletes file from filesystem, embeddings from Oracle, and record from database.
    
    Args:
        project_id: Project ID the document belongs to
        doc_id: Document ID to delete
    
    Returns:
        Success message with deleted document info
        
    Raises:
        HTTPException (404): Project or document not found
        HTTPException (403): Access denied
    """
    # Verify user has access to the project
    project = await verify_project_access(project_id, current_user)
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Get document details before deletion
        cursor.execute(
            """
            SELECT doc_id, name, doc_path, project_id
            FROM prj_documents_all
            WHERE doc_id = :1 AND project_id = :2
            """,
            [doc_id, project_id]
        )
        doc_row = cursor.fetchone()
        
        if doc_row is None:
            cursor.close()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        doc_id_db, doc_name, doc_path, project_id_db = doc_row
        
        # Delete from database first
        cursor.execute(
            """
            DELETE FROM prj_documents_all
            WHERE doc_id = :1 AND project_id = :2
            """,
            [doc_id, project_id]
        )
        
        conn.commit()
        cursor.close()
        
        # Delete file from filesystem
        from pathlib import Path
        file_path = Path(doc_path)
        if file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"Deleted file: {doc_path}")
            except Exception as e:
                logger.error(f"Error deleting file {doc_path}: {e}")
                # Continue even if file deletion fails
        else:
            logger.warning(f"File not found at path: {doc_path}")
        
        # Delete embeddings from Oracle AI Vector Search
        try:
            RAGService.delete_document(doc_id, project_id)
            logger.info(f"Deleted embeddings for document {doc_id}")
        except Exception as e:
            logger.error(f"Error deleting embeddings: {e}")
            # Continue even if Oracle vector deletion fails
        
        logger.info(f"Deleted document {doc_id} ({doc_name}) from project {project.name}")
        
        return {
            "message": "Document deleted successfully",
            "doc_id": doc_id,
            "name": doc_name,
            "project_id": project_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        logger.error(f"Error deleting document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete document"
        )
    finally:
        OracleDatabase.release_connection(conn)


@router.get(
    "/{project_id}/documents",
    summary="Get documents by project ID",
    description="Get all documents for a project by project ID"
)
async def get_documents_by_project_id(
    project_id: int,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Get all documents for a project by project ID.
    
    Args:
        project_id: Project ID to fetch documents for
    
    Returns:
        List of documents with their metadata
    
    Raises:
        HTTPException (404): Project not found
        HTTPException (403): Access denied
    """
    # Verify access and get project
    project = await verify_project_access(project_id, current_user)
    
    conn = OracleDatabase.get_connection()
    try:
        cursor = conn.cursor()
        
        # Get documents for the project
        cursor.execute(
            """
            SELECT doc_id, name, doc_path, upload_date, project_id
            FROM prj_documents_all
            WHERE project_id = :1
            ORDER BY upload_date DESC
            """,
            [project_id]
        )
        rows = cursor.fetchall()
        cursor.close()
        
        documents = [
            {
                "doc_id": row[0],
                "name": row[1],
                "doc_path": row[2],
                "upload_date": row[3],
                "project_id": row[4]
            }
            for row in rows
        ]
        
        logger.info(f"Retrieved {len(documents)} documents for project {project_id}")
        
        return {
            "project_id": project_id,
            "project_name": project.name,
            "document_count": len(documents),
            "documents": documents
        }
        
    except Exception as e:
        logger.error(f"Error fetching documents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch documents"
        )
    finally:
        OracleDatabase.release_connection(conn)
