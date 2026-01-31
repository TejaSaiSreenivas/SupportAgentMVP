# Support Agent Backend

Enterprise-grade backend service for the AI-Powered Customer Support System. Built with FastAPI, featuring multi-agent orchestration, RAG (Retrieval Augmented Generation), real-time database integration, and hierarchical multi-tenancy.

> **📘 For complete project documentation, see the [main README](../README.md) in the root directory.**

## 🌟 Key Features

### 🤖 Multi-Agent Architecture (CrewAI)
- **Support Coordinator**: Intelligent query routing and response orchestration
- **Knowledge Specialist**: RAG-powered documentation search and synthesis
- **Data Analyst**: Real-time operational data retrieval from Oracle DB

### 📚 RAG (Retrieval Augmented Generation)
- Vector database powered by **Qdrant**
- Semantic search using **Google Vertex AI** text-embedding-004
- Document processing: PDF, DOCX, XLSX, images (OCR), TXT
- Project-level document isolation
- Intelligent chunking and embedding strategies

### 🔐 Security & Multi-Tenancy
- **Hierarchical structure**: Organization → Projects → Users
- JWT-based authentication with role-based access control
- Project-level data isolation
- Secure password hashing with bcrypt

### 🚀 Advanced AI Integration
- **Google Vertex AI** (gemini-2.0-flash-exp) for generation
- **LiteLLM** for unified LLM routing
- Streaming responses for real-time user experience
- Sentence-by-sentence response delivery

### 💾 Data Management
- **Oracle Database** connection pooling for high-performance queries
- **Redis** distributed caching for semantic schemas and FAQ optimization
- **MCP (Model Context Protocol)** server for database integration
- Cached query results for improved response times

### 📊 File Processing
- Multi-format support: PDF, DOCX, XLSX, images
- Tesseract OCR for image text extraction
- Intelligent text chunking with overlap
- Batch document upload and processing

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                          │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Auth API   │  │ Projects API │  │  Chat API    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │         CrewAI Multi-Agent System                   │    │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐     │    │
│  │  │ Support    │ │ Knowledge  │ │   Data     │     │    │
│  │  │Coordinator │ │ Specialist │ │  Analyst   │     │    │
│  │  └────────────┘ └────────────┘ └────────────┘     │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ RAG Service  │  │  MCP Server  │  │Cache Manager │      │
│  │  (Qdrant)    │  │   (Oracle)   │  │   (Redis)    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                               │
└─────────────────────────────────────────────────────────────┘
           ↓                    ↓                    ↓
    ┌──────────┐         ┌──────────┐         ┌──────────┐
    │  Qdrant  │         │  Oracle  │         │  Redis   │
    │  Vector  │         │    DB    │         │  Cache   │
    │    DB    │         │          │         │          │
    └──────────┘         └──────────┘         └──────────┘
           ↓
    ┌──────────┐
    │ Vertex   │
    │   AI     │
    │ (Google) │
    └──────────┘
```

## 📋 Prerequisites

- **Python**: 3.10 - 3.13 (Note: Python 3.13.5 requires special handling for CrewAI)
- **Redis**: 5.x or later
- **Qdrant**: Vector database (local or cloud)
- **Oracle Database**: 12c or later
- **Google Cloud Platform**: Account with Vertex AI enabled
- **Tesseract OCR**: For image text extraction

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
# or
source .venv/bin/activate  # Linux/Mac
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the backend directory:

```env
# JWT & Security
JWT_SECRET="your-secret-key-here"
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Oracle Database
DB_USER="your_db_user"
DB_PASSWORD="your_db_password"
DSN="host:port/service_name"
MIN_POOL=2
MAX_POOL=5

# Qdrant Vector Database
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_NAME=documents
QDRANT_VECTOR_SIZE=768

# Google Vertex AI
GCP_PROJECT_ID="your-project-id"
GCP_LOCATION="us-central1"
GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"

# AI Models
GEMINI_MODEL="gemini-2.0-flash-exp"
EMBEDDING_MODEL="text-embedding-004"

# File Storage
UPLOAD_DIR=./project_data

# Application
APP_NAME="Support Agent Backend"
APP_VERSION="1.0.0"
DEBUG=False
```

### 4. Setup Google Cloud Credentials

```bash
# Create service account
gcloud iam service-accounts create vertex-ai-sa --display-name="Vertex AI Service Account"

# Grant required roles
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:vertex-ai-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:vertex-ai-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/serviceusage.serviceUsageConsumer"

# Create and download key
gcloud iam service-accounts keys create vertex-ai-key.json \
    --iam-account=vertex-ai-sa@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

### 5. Start Redis

```bash
redis-server
```

### 6. Start Qdrant

```bash
# Using Docker
docker run -p 6333:6333 qdrant/qdrant

# Or download binary from https://qdrant.tech/
```

### 7. Run the Application

```bash
python -m uvicorn main:app --reload
```

The API will be available at: `http://localhost:8000`

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 📁 Project Structure

```
backend/
├── app/
│   ├── agent/                      # CrewAI Multi-Agent System
│   │   ├── config/
│   │   │   ├── agents.yaml        # Agent definitions
│   │   │   └── tasks.yaml         # Task workflows
│   │   └── support_agent.py       # Agent orchestration logic
│   │
│   ├── api/                       # FastAPI Routes
│   │   ├── auth.py               # Authentication endpoints
│   │   ├── users.py              # User management
│   │   ├── organizations.py      # Organization management
│   │   ├── projects.py           # Project & document management
│   │   ├── chat.py               # Chat/query endpoints
│   │   └── deps.py               # Dependency injection
│   │
│   ├── core/                     # Core Configuration
│   │   ├── config.py            # Settings management
│   │   ├── database.py          # Oracle DB connection
│   │   └── security.py          # JWT & password utils
│   │
│   ├── mcp/                      # Model Context Protocol
│   │   ├── oracle_mcp_server.py # MCP server for Oracle DB
│   │   └── cache_manager.py     # Redis caching layer
│   │
│   ├── models/                   # Pydantic Models
│   │   └── user.py              # User schemas
│   │
│   └── services/                # Business Logic
│       ├── rag_service.py       # RAG implementation
│       └── parser.py            # Document processing
│
├── project_data/                 # Uploaded documents storage
├── .env                         # Environment configuration
├── main.py                      # Application entry point
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## 🔌 API Endpoints

### Authentication
- `POST /auth/register` - Register new user
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user

### Organizations
- `POST /organizations` - Create organization
- `GET /organizations` - List user's organizations
- `GET /organizations/{id}` - Get organization details
- `PUT /organizations/{id}` - Update organization
- `DELETE /organizations/{id}` - Delete organization

### Projects
- `POST /projects` - Create project
- `GET /projects` - List projects (filtered by organization)
- `GET /projects/{id}` - Get project details
- `PUT /projects/{id}` - Update project
- `DELETE /projects/{id}` - Delete project
- `POST /projects/{id}/documents` - Upload documents
- `GET /projects/{id}/documents` - List project documents
- `DELETE /projects/{project_id}/documents/{doc_id}` - Delete document

### Chat/Query
- `POST /chat` - Query the AI support system with streaming response
  - Supports both knowledge base and real-time data queries
  - Returns sentence-by-sentence streaming for better UX

### Users
- `GET /users` - List users in organization
- `POST /users` - Create user
- `GET /users/{id}` - Get user details
- `PUT /users/{id}` - Update user
- `DELETE /users/{id}` - Delete user

### Health
- `GET /health` - Health check endpoint

## 🔧 Key Technologies

### Backend Framework
- **FastAPI** 0.128.0 - Modern, fast web framework
- **Uvicorn** 0.40.0 - ASGI server
- **Pydantic** 2.12.5 - Data validation

### AI & Machine Learning
- **CrewAI** 1.9.3 - Multi-agent orchestration
- **LiteLLM** 1.81.5 - Unified LLM interface
- **Google Cloud AI Platform** 1.135.0 - Vertex AI integration
- **LangChain** 0.3.19 - LLM application framework
- **LangChain Google Vertex AI** 2.0.12 - Vertex AI integration

### Vector Database & Search
- **Qdrant Client** 1.16.2 - Vector similarity search
- **Vertex AI Embeddings** - text-embedding-004 model

### Database & Caching
- **Oracle DB** (oracledb 3.4.1) - Relational database
- **Redis** 5.2.5 - Distributed caching
- **MCP** 1.3.2 - Model Context Protocol

### Document Processing
- **PyPDF** 6.6.2 - PDF extraction
- **python-docx** 1.2.0 - Word document processing
- **openpyxl** 3.1.5 - Excel processing
- **Pillow** 12.1.0 - Image processing
- **pytesseract** 0.3.13 - OCR for images
- **lxml** 6.0.2 - XML/HTML parsing

### Security
- **bcrypt** 5.0.0 - Password hashing
- **python-jose** 3.5.0 - JWT tokens
- **cryptography** 46.0.4 - Encryption utilities

## 🎯 Usage Examples

### 1. Register and Login

```bash
# Register a new user
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "full_name": "John Doe",
    "password": "SecurePass123!",
    "role": "admin"
  }'

# Login
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=SecurePass123!"
```

### 2. Create Organization and Project

```bash
# Create organization
curl -X POST "http://localhost:8000/organizations" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Acme Corp",
    "description": "Main organization"
  }'

# Create project
curl -X POST "http://localhost:8000/projects" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Customer Support KB",
    "description": "Customer support knowledge base",
    "org_id": 1
  }'
```

### 3. Upload Documents

```bash
curl -X POST "http://localhost:8000/projects/1/documents" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "files=@document1.pdf" \
  -F "files=@document2.docx" \
  -F "files=@image.png"
```

### 4. Query the AI Assistant

```bash
# Streaming query
curl -N -X POST "http://localhost:8000/chat?query=How%20do%20I%20reset%20my%20password?&project_id=1" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🔐 Security Best Practices

1. **Environment Variables**: Never commit `.env` files to version control
2. **JWT Secret**: Use a strong, randomly generated secret key
3. **Service Account**: Restrict GCP service account permissions to minimum required
4. **CORS**: Configure `allow_origins` for production (currently set to `["*"]`)
5. **Password Policy**: Implement password complexity requirements
6. **Rate Limiting**: Add rate limiting for production environments
7. **HTTPS**: Use HTTPS in production
8. **Database**: Use connection pooling and prepared statements

## 📊 Performance Optimization

### Caching Strategy
- **Redis Cache**: Semantic schemas and FAQ results cached
- **TTL**: 24 hours for semantic schemas, 1 hour for FAQ results
- **Cache Keys**: Prefixed with `mcp:schema:*` and `mcp:faq:*`

### Database Connection Pooling
- **Min Pool**: 2 connections
- **Max Pool**: 5 connections
- **Automatic failover**: Connection retry logic

### Streaming Responses
- **Sentence-by-sentence**: Responses streamed to improve perceived performance
- **Lower latency**: Time-to-first-token optimization with Vertex AI streaming

### Document Processing
- **Chunking**: Intelligent text splitting with 1000 char chunks, 200 char overlap
- **Batch Processing**: Multiple documents processed in parallel
- **Vector Indexing**: Efficient similarity search with Qdrant

## 🐛 Troubleshooting

### Common Issues

#### 1. CrewAI Import Error
```
ModuleNotFoundError: No module named 'crewai'
```
**Solution**: Ensure Python version is 3.10-3.13 and reinstall:
```bash
pip install crewai[tools]==1.9.3 litellm==1.81.5
```

#### 2. Vertex AI Authentication Error
```
403 Caller does not have required permission
```
**Solution**: Set environment variables and grant service account roles:
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"
export GOOGLE_CLOUD_PROJECT="your-project-id"
```

#### 3. Redis Connection Error
```
ConnectionError: Error connecting to Redis
```
**Solution**: Start Redis server:
```bash
redis-server
```

#### 4. Qdrant Connection Error
```
ConnectionError: Cannot connect to Qdrant
```
**Solution**: Verify Qdrant is running on correct port:
```bash
docker run -p 6333:6333 qdrant/qdrant
```

#### 5. Oracle Database Connection Error
```
DatabaseError: DPI-1047: Cannot locate a 64-bit Oracle Client library
```
**Solution**: Install Oracle Instant Client or use Thin mode in connection string

## 🔄 Migration from Google GenAI to Vertex AI

See [VERTEX_AI_MIGRATION.md](VERTEX_AI_MIGRATION.md) for detailed migration guide including:
- Changes summary
- Setup instructions
- Authentication configuration
- Testing procedures
- Rollback plan

## 📈 Monitoring & Logging

### Application Logs
```python
# Configure log level in .env
DEBUG=True  # Enables DEBUG level logging
```

### Vertex AI Monitoring
```bash
# View API calls
gcloud logging read "resource.type=aiplatform.googleapis.com/Endpoint" \
    --limit 10 \
    --format json
```

### Redis Monitoring
```bash
redis-cli INFO stats
redis-cli KEYS "mcp:*"
```

### Database Connection Pool
```python
# Check pool status in logs
# Look for: "Database initialized" and "Oracle connection pool closed"
```

## 🧪 Testing

### Run Health Check
```bash
curl http://localhost:8000/health
```

### Test RAG Service
```python
from app.services.rag_service import RAGService

# Initialize
RAGService.initialize()

# Test search
results = RAGService.search_documents(
    query="password reset",
    project_id=1,
    top_k=5
)
```

### Test MCP Server
```bash
python test_mcp_server.py
```

## 📝 Development

### Adding New Agents

Edit `app/agent/config/agents.yaml`:
```yaml
new_agent:
  role: >
    Agent role description
  goal: >
    Agent goal
  backstory: >
    Agent background
  memory: true
  verbose: true
  tools:
    - tool_name
```

### Adding New Tasks

Edit `app/agent/config/tasks.yaml`:
```yaml
new_task:
  description: >
    Task description with {variables}
  expected_output: >
    Expected output format
  agent: agent_name
  context_variables:
    - variable_name
```

### Adding New API Endpoints

1. Create route in `app/api/`
2. Add to `main.py`:
```python
from app.api import new_router
app.include_router(new_router.router)
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

[Add your license information here]

## 👥 Team

- **Development Team**: [Your team information]
- **Contact**: [Support email/contact information]

## 🔗 Related Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [CrewAI Documentation](https://docs.crewai.com/)
- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [Redis Documentation](https://redis.io/documentation)

## 🎓 Learning Resources

- [RAG Implementation Guide](https://python.langchain.com/docs/use_cases/question_answering/)
- [Multi-Agent Systems](https://docs.crewai.com/concepts/agents)
- [Vector Databases](https://qdrant.tech/documentation/concepts/)
- [FastAPI Best Practices](https://fastapi.tiangolo.com/tutorial/bigger-applications/)

---

**Built with ❤️ using FastAPI, CrewAI, and Google Vertex AI**
