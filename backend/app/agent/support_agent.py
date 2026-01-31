"""
Customer Support System with Intelligent RAG and Real-Time Data Routing
Uses CrewAI for orchestration, Gemini for LLM, RAG for knowledge, and Oracle MCP for real-time data.
"""

from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import BaseTool
from typing import Dict, Any, List, Optional
import yaml
import json
from pathlib import Path
from datetime import datetime
import os

from app.services.rag_service import RAGService
from app.core.config import settings
from app.core.database import OracleDatabase


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

class RAGSearchTool(BaseTool):
    """
    Searches the vector database knowledge base using semantic search.
    Integrates with RAGService (Qdrant + Gemini embeddings).
    """
    name: str = "RAG Search Tool"
    description: str = (
        "Searches the vector database knowledge base using semantic search. "
        "Input should be a natural language query and project_id (format: 'query|project_id'). "
        "Returns relevant documents with similarity scores from the knowledge base."
    )
    
    def _run(self, query_and_project: str) -> str:
        """Search RAG knowledge base"""
        try:
            # Parse input: "query|project_id"
            parts = query_and_project.split("|")
            if len(parts) != 2:
                return "Error: Input must be in format 'query|project_id'"
            
            query = parts[0].strip()
            project_id = int(parts[1].strip())
            
            # Search using RAGService
            documents = RAGService.search_documents(
                query=query,
                project_id=project_id,
                top_k=5
            )
            
            if not documents:
                return f"No relevant documents found for query: {query}"
            
            # Format results
            result = f"Found {len(documents)} relevant documents:\n\n"
            for i, doc in enumerate(documents, 1):
                result += f"Document {i} (Score: {doc['score']:.3f}):\n"
                result += f"Source: {doc['filename']}\n"
                result += f"Content: {doc['text'][:500]}...\n\n"
            
            return result
            
        except Exception as e:
            return f"Error searching RAG: {str(e)}"


class OracleMCPTool(BaseTool):
    """
    Executes SQL queries on Oracle database.
    Connects directly to the same database used by the application.
    """
    name: str = "Oracle Database Query Tool"
    description: str = (
        "Executes READ-ONLY SQL SELECT queries on Oracle database. "
        "Input should be a valid SQL SELECT query string. "
        "Returns query results as formatted JSON. "
        "Use for real-time operational data: orders, inventory, accounts, transactions. "
        "SECURITY: Only SELECT queries are allowed."
    )
    
    def _run(self, sql_query: str) -> str:
        """Execute SQL query on Oracle database"""
        try:
            # Security: Only allow SELECT statements
            query_upper = sql_query.strip().upper()
            if not query_upper.startswith("SELECT"):
                return json.dumps({
                    "error": "Only SELECT queries are allowed for security reasons"
                })
            
            # Check for dangerous keywords
            dangerous_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "TRUNCATE", "ALTER", "CREATE"]
            if any(keyword in query_upper for keyword in dangerous_keywords):
                return json.dumps({
                    "error": "Query contains forbidden keywords. Only SELECT allowed."
                })
            
            # Execute query
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            
            # Limit results to prevent memory issues
            limited_query = f"SELECT * FROM ({sql_query}) WHERE ROWNUM <= 100"
            cursor.execute(limited_query)
            
            # Get column names
            columns = [desc[0] for desc in cursor.description]
            
            # Fetch results
            rows = cursor.fetchall()
            
            cursor.close()
            OracleDatabase.release_connection(connection)
            
            # Convert to list of dictionaries
            results = [dict(zip(columns, row)) for row in rows]
            
            result = {
                "success": True,
                "columns": columns,
                "rows": results,
                "count": len(results),
                "timestamp": datetime.now().isoformat()
            }
            
            return json.dumps(result, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({
                "error": str(e),
                "query": sql_query
            })



class DatabaseSchemaHelper(BaseTool):
    """
    Provides information about available database tables and their structure.
    Helps construct appropriate SQL queries.
    """
    name: str = "Database Schema Helper"
    description: str = (
        "Get information about database tables and columns. "
        "Input options: "
        "1. 'list_tables' - List all available tables "
        "2. 'describe:TABLE_NAME' - Get columns and structure of a specific table. "
        "Returns schema information to help construct SQL queries."
    )
    
    def _run(self, command: str) -> str:
        """Get database schema information"""
        try:
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            
            if command == "list_tables":
                # List all user tables
                cursor.execute("""
                    SELECT table_name
                    FROM user_tables
                    ORDER BY table_name
                """)
                tables = cursor.fetchall()
                result = "Available tables:\n" + "\n".join([f"- {t[0]}" for t in tables])
                
            elif command.startswith("describe:"):
                # Describe specific table
                table_name = command.split(":")[1].strip().upper()
                cursor.execute("""
                    SELECT column_name, data_type, nullable
                    FROM user_tab_columns
                    WHERE table_name = :table_name
                    ORDER BY column_id
                """, {"table_name": table_name})
                
                columns = cursor.fetchall()
                if not columns:
                    result = f"Table '{table_name}' not found"
                else:
                    result = f"Table: {table_name}\nColumns:\n"
                    for col in columns:
                        nullable = "NULL" if col[2] == 'Y' else "NOT NULL"
                        result += f"- {col[0]}: {col[1]} ({nullable})\n"
            else:
                result = "Invalid command. Use 'list_tables' or 'describe:TABLE_NAME'"
            
            cursor.close()
            OracleDatabase.release_connection(connection)
            return result
            
        except Exception as e:
            return f"Error accessing database schema: {str(e)}"


# ============================================================================
# CONFIGURATION LOADER
# ============================================================================

def load_config(config_path: Path) -> Dict[str, Any]:
    """Load YAML configuration file"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)



# ============================================================================
# AGENT FACTORY
# ============================================================================

def create_gemini_llm() -> LLM:
    """Create Gemini LLM instance for CrewAI agents using Vertex AI"""
    # OLD: Using genai API
    # return LLM(
    #     model=f"gemini/{settings.GEMINI_MODEL}",
    #     api_key=settings.GOOGLE_API_KEY,
    #     temperature=0.7
    # )
    
    # NEW: Using Vertex AI with Application Default Credentials (ADC)
    # Set required environment variables for Vertex AI authentication
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = settings.GOOGLE_APPLICATION_CREDENTIALS
    os.environ['GOOGLE_CLOUD_PROJECT'] = settings.GCP_PROJECT_ID
    os.environ['VERTEXAI_PROJECT'] = settings.GCP_PROJECT_ID
    os.environ['VERTEXAI_LOCATION'] = settings.GCP_LOCATION
    
    return LLM(
        model=f"vertex_ai/{settings.GEMINI_MODEL}",
        temperature=0.7
    )


def create_agents(agents_config: Dict[str, Any], tools: Dict[str, Any]) -> Dict[str, Agent]:
    """Create agents from configuration with Gemini LLM"""
    agents = {}
    gemini_llm = create_gemini_llm()
    
    # Support Coordinator - Routes queries and manages conversation
    agents['support_coordinator'] = Agent(
        role=agents_config['support_coordinator']['role'],
        goal=agents_config['support_coordinator']['goal'],
        backstory=agents_config['support_coordinator']['backstory'],
        llm=gemini_llm,
        verbose=agents_config['support_coordinator'].get('verbose', True),
        memory=True,
        allow_delegation=True
    )
    
    # Knowledge Specialist - Uses RAG for documentation/knowledge
    agents['knowledge_specialist'] = Agent(
        role=agents_config['knowledge_specialist']['role'],
        goal=agents_config['knowledge_specialist']['goal'],
        backstory=agents_config['knowledge_specialist']['backstory'],
        tools=[tools['rag_search_tool']],
        llm=gemini_llm,
        verbose=agents_config['knowledge_specialist'].get('verbose', True),
        memory=True
    )
    
    # Data Analyst - Queries Oracle database for real-time data
    agents['data_analyst'] = Agent(
        role=agents_config['data_analyst']['role'],
        goal=agents_config['data_analyst']['goal'],
        backstory=agents_config['data_analyst']['backstory'],
        tools=[tools['oracle_db_tool'], tools['schema_helper_tool']],
        llm=gemini_llm,
        verbose=agents_config['data_analyst'].get('verbose', True),
        memory=True
    )
    
    # Response Synthesizer - Combines results into final response
    agents['response_synthesizer'] = Agent(
        role=agents_config['response_synthesizer']['role'],
        goal=agents_config['response_synthesizer']['goal'],
        backstory=agents_config['response_synthesizer']['backstory'],
        llm=gemini_llm,
        verbose=agents_config['response_synthesizer'].get('verbose', True),
        memory=True
    )
    
    return agents



# ============================================================================
# TASK FACTORY
# ============================================================================

def create_tasks(
    tasks_config: Dict[str, Any],
    agents: Dict[str, Agent],
    customer_query: str,
    project_id: int,
    conversation_history: Optional[List[Dict]] = None
) -> List[Task]:
    """Create tasks from configuration with dynamic variables"""
    
    if conversation_history is None:
        conversation_history = []
    
    tasks = []
    
    # Task 1: Query Classification
    tasks.append(Task(
        description=tasks_config['query_classification_task']['description'].format(
            customer_query=customer_query
        ),
        expected_output=tasks_config['query_classification_task']['expected_output'],
        agent=agents['support_coordinator']
    ))
    
    # Task 2: Knowledge Retrieval (RAG)
    tasks.append(Task(
        description=tasks_config['knowledge_retrieval_task']['description'].format(
            customer_query=customer_query,
            classification_result="{classification_result}",
        ) + f"\n\nNote: Use project_id={project_id} when calling RAG Search Tool",
        expected_output=tasks_config['knowledge_retrieval_task']['expected_output'],
        agent=agents['knowledge_specialist'],
        context=[tasks[0]]
    ))
    
    # Task 3: Database Query (Real-time data from Oracle)
    tasks.append(Task(
        description=tasks_config['database_query_task']['description'].format(
            customer_query=customer_query,
            classification_result="{classification_result}",
            entities="{entities}"
        ),
        expected_output=tasks_config['database_query_task']['expected_output'],
        agent=agents['data_analyst'],
        context=[tasks[0]]
    ))
    
    # Task 4: Response Generation
    tasks.append(Task(
        description=tasks_config['response_generation_task']['description'].format(
            customer_query=customer_query,
            knowledge_retrieval_result="{knowledge_retrieval_result}",
            database_query_result="{database_query_result}",
            conversation_history=str(conversation_history)
        ),
        expected_output=tasks_config['response_generation_task']['expected_output'],
        agent=agents['response_synthesizer'],
        context=[tasks[0], tasks[1], tasks[2]]
    ))
    
    return tasks



# ============================================================================
# CREW ORCHESTRATION
# ============================================================================

class CustomerSupportCrew:
    """
    Main orchestration class for customer support crew.
    Uses CrewAI for multi-agent orchestration with memory management.
    Routes queries between RAG (knowledge base) and Oracle DB (real-time data).
    """
    
    def __init__(self, config_dir: str = None):
        """
        Initialize the support crew with agents, tools, and configuration.
        
        Args:
            config_dir: Path to config directory (defaults to same directory as this file)
        """
        if config_dir is None:
            config_dir = Path(__file__).parent / "config"
        else:
            config_dir = Path(config_dir)
        
        # Load configurations
        self.agents_config = load_config(config_dir / "agents.yaml")
        self.tasks_config = load_config(config_dir / "tasks.yaml")
        
        # Note: RAGService is initialized in main.py startup
        # No need to initialize here
        
        # Initialize tools
        self.tools = {
            'rag_search_tool': RAGSearchTool(),
            'oracle_db_tool': OracleMCPTool(),
            'schema_helper_tool': DatabaseSchemaHelper()
        }
        
        # Create agents with Gemini LLM
        self.agents = create_agents(self.agents_config, self.tools)
        
        # Conversation history for context
        self.conversation_history = []
    
    def process_query(
        self,
        customer_query: str,
        project_id: int,
        user_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a customer query through the crew.
        
        Args:
            customer_query: The customer's question or request
            project_id: Project ID for RAG filtering and context
            user_context: Optional user context (customer_id, preferences, etc.)
        
        Returns:
            Dict containing response and metadata
        """
        try:
            # Create tasks for this query
            tasks = create_tasks(
                self.tasks_config,
                self.agents,
                customer_query,
                project_id,
                self.conversation_history
            )
            
            # Create crew with memory enabled
            crew = Crew(
                agents=list(self.agents.values()),
                tasks=tasks,
                process=Process.sequential,
                verbose=True,
                memory=True  # Enable CrewAI's built-in memory
            )
            
            # Execute crew
            result = crew.kickoff()
            
            # Extract the actual text from CrewAI result
            # CrewAI returns a CrewOutput object with raw, json_dict, pydantic, tasks_output properties
            if hasattr(result, 'raw'):
                response_text = result.raw
            elif hasattr(result, 'tasks_output') and result.tasks_output:
                # Get the last task output (final response)
                response_text = str(result.tasks_output[-1].raw) if result.tasks_output[-1].raw else str(result)
            else:
                response_text = str(result)
            
            # Update conversation history
            self.conversation_history.append({
                "query": customer_query,
                "response": response_text,
                "timestamp": datetime.now().isoformat(),
                "project_id": project_id
            })
            
            # Keep only last 10 conversations to manage memory
            if len(self.conversation_history) > 10:
                self.conversation_history = self.conversation_history[-10:]
            
            return {
                "success": True,
                "response": response_text,
                "timestamp": datetime.now().isoformat(),
                "conversation_turn": len(self.conversation_history)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def get_conversation_history(self) -> List[Dict]:
        """Get conversation history"""
        return self.conversation_history
    
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def create_support_crew(config_dir: Optional[str] = None) -> CustomerSupportCrew:
    """
    Factory function to create a CustomerSupportCrew instance.
    
    Args:
        config_dir: Path to configuration directory
    
    Returns:
        Configured CustomerSupportCrew instance
    """
    return CustomerSupportCrew(config_dir=config_dir)


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    """
    Example usage of the Customer Support Crew
    """
    # Initialize crew
    crew = create_support_crew()
    
    # Example queries
    queries = [
        ("What is your refund policy?", 1),  # Knowledge Base query
        ("What is the status of order #12345?", 1),  # Real-time data query
        ("I can't access my recent transactions, how do I do it?", 1)  # Hybrid query
    ]
    
    for query, project_id in queries:
        print(f"\n{'='*80}")
        print(f"Query: {query}")
        print(f"{'='*80}\n")
        
        result = crew.process_query(query, project_id)
        
        if result["success"]:
            print(f"Response:\n{result['response']}\n")
        else:
            print(f"Error: {result['error']}\n")