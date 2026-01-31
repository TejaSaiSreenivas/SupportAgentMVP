"""
Pydantic models for User, Organization, and Project entities.
Includes both database models and API request/response schemas.
"""

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List
from datetime import datetime


# ============= Database Models =============

class UserDB(BaseModel):
    """
    Database model for User.
    Represents a user record from the database.
    """
    id: int
    email: EmailStr
    first_name: str
    last_name: Optional[str] = None
    hashed_password: str
    creation_date: datetime
    last_login: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class OrganizationDB(BaseModel):
    """
    Database model for Organization.
    Represents an organization record from the database.
    """
    id: int
    name: str
    creation_date: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ProjectDB(BaseModel):
    """
    Database model for Project.
    Represents a project record from the database.
    Projects belong to an Organization and can have multiple Users.
    """
    id: int
    name: str
    description: Optional[str] = None
    organization_id: int
    creation_date: datetime
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: bool = True
    
    model_config = ConfigDict(from_attributes=True)


class UserProjectDB(BaseModel):
    """
    Database model for User-Project association (Many-to-Many).
    A user can be assigned to multiple projects.
    """
    user_id: int
    project_id: int
    assigned_date: datetime
    role: Optional[str] = None  # e.g., "member", "admin", "viewer"
    
    model_config = ConfigDict(from_attributes=True)


# ============= API Request Models =============

class UserRegisterRequest(BaseModel):
    """
    Request model for user registration.
    """
    email: EmailStr = Field(..., description="User email address")
    first_name: str = Field(..., min_length=1, max_length=50, description="User's first name")
    last_name: Optional[str] = Field(None, max_length=50, description="User's last name")
    password: str = Field(..., min_length=8, description="User password (minimum 8 characters)")


class UserLoginRequest(BaseModel):
    """
    Request model for user login.
    """
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class ProjectCreateRequest(BaseModel):
    """
    Request model for creating a new project.
    """
    name: str = Field(..., min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(None, description="Project description")
    organization_id: int = Field(..., description="Organization ID this project belongs to")
    start_date: Optional[datetime] = Field(None, description="Project start date")
    end_date: Optional[datetime] = Field(None, description="Project end date")


class ProjectUpdateRequest(BaseModel):
    """
    Request model for updating a project.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(None, description="Project description")
    start_date: Optional[datetime] = Field(None, description="Project start date")
    end_date: Optional[datetime] = Field(None, description="Project end date")
    is_active: Optional[bool] = Field(None, description="Whether the project is active")


class OrganizationCreateRequest(BaseModel):
    """
    Request model for creating a new organization.
    """
    name: str = Field(..., min_length=1, max_length=255, description="Organization name")


class OrganizationUpdateRequest(BaseModel):
    """
    Request model for updating an organization.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Organization name")


class UserProjectAssignment(BaseModel):
    """
    Request model for assigning a user to a project.
    """
    user_id: int = Field(..., description="User ID to assign")
    role: Optional[str] = Field("member", description="Role in the project (member, admin, viewer)")


# ============= API Response Models =============

class UserResponse(BaseModel):
    """
    Response model for User information (without sensitive data).
    """
    id: int
    email: EmailStr
    first_name: str
    last_name: Optional[str] = None
    creation_date: datetime
    last_login: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class OrganizationResponse(BaseModel):
    """
    Response model for Organization information.
    """
    id: int
    name: str
    creation_date: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ProjectResponse(BaseModel):
    """
    Response model for Project information.
    """
    id: int
    name: str
    description: Optional[str] = None
    organization_id: int
    creation_date: datetime
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: bool = True
    
    model_config = ConfigDict(from_attributes=True)


class ProjectWithUsersResponse(BaseModel):
    """
    Response model for Project with assigned users.
    """
    project: ProjectResponse
    users: List[UserResponse]
    
    model_config = ConfigDict(from_attributes=True)


class UserRegisterResponse(BaseModel):
    """
    Response model for successful user registration.
    """
    message: str
    user: UserResponse


class TokenResponse(BaseModel):
    """
    Response model for JWT token (login).
    Includes user information for frontend context.
    """
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
    organizations: List[OrganizationResponse]
