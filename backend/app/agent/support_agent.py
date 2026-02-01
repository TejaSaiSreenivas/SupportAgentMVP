"""
Customer Support System with Intelligent RAG and Real-Time Data Routing
Uses CrewAI for orchestration, Gemini for LLM, RAG for knowledge, and Oracle Database for real-time data.
"""

from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import BaseTool
from typing import Dict, Any, List, Optional
import yaml
import json
from pathlib import Path
from datetime import datetime
import os
import logging

from app.services.rag_service import RAGService
from app.core.config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Import WinfoBots tools (standalone functions, not MCP server)
from app.mcp.WinfoBots.tools import get_invoice_count, get_invoices, get_error_messages, approve_invoice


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
        logger.info(f"[RAGSearchTool] Called with input: {query_and_project[:100]}...")
        try:
            # Parse input: "query|project_id"
            parts = query_and_project.split("|")
            if len(parts) != 2:
                return json.dumps({
                    "error": "Invalid input format",
                    "received": query_and_project,
                    "expected_format": "query|project_id",
                    "example": "What is your refund policy?|1",
                    "developer_note": "RAGSearchTool requires pipe-separated query and project_id"
                })
            
            query = parts[0].strip()
            try:
                project_id = int(parts[1].strip())
            except ValueError:
                return json.dumps({
                    "error": "Invalid project_id",
                    "received": parts[1],
                    "expected": "Integer value",
                    "developer_note": "project_id must be a valid integer"
                })
            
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
            error_response = {
                "error": "RAGSearchTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "input_received": query_and_project,
                "developer_note": "Check RAGService connection and input format"
            }
            logger.error(f"[RAGSearchTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class WinfoBotsInvoiceCountTool(BaseTool):
    """
    Get the count of invoices from Oracle Database based on filters.
    Integrates with WinfoBots MCP Server.
    """
    name: str = "Invoice Count Tool"
    description: str = (
        "Get the count of invoices based on filters like status, supplier_name, date, or date_range. "
        "Input should be a JSON string with optional filters: "
        "{\"status\": \"Created\", \"supplier_name\": \"ABC Corp\", \"date_range\": \"last_7_days\"}. "
        "Supported date_ranges: today, yesterday, this_week, last_week, this_month, last_month, "
        "last_7_days, last_30_days, last_90_days, or custom range [start_date, end_date]."
    )
    
    def _run(self, filters_json: str) -> str:
        """Get invoice count from Oracle DB"""
        logger.info(f"[WinfoBotsInvoiceCountTool] Called with input: {filters_json}")
        try:
            # Parse JSON filters
            filters = json.loads(filters_json) if filters_json and filters_json != '{}' else {}
            
            # Extract parameters
            status = filters.get('status')
            supplier_name = filters.get('supplier_name')
            date = filters.get('date')
            date_range = filters.get('date_range')
            
            # Call MCP server function
            count = get_invoice_count(
                status=status,
                supplier_name=supplier_name,
                date=date,
                date_range=date_range
            )
            
            return f"Invoice count: {count}"
            
        except json.JSONDecodeError as e:
            error_response = {
                "error": "Invalid JSON format",
                "exception": str(e),
                "input_received": filters_json,
                "developer_note": "Input must be valid JSON with optional filters"
            }
            logger.error(f"[WinfoBotsInvoiceCountTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)
        except Exception as e:
            error_response = {
                "error": "WinfoBotsInvoiceCountTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "input_received": filters_json,
                "developer_note": "Check Oracle DB connection and filter format"
            }
            logger.error(f"[WinfoBotsInvoiceCountTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class WinfoBotsInvoiceDataTool(BaseTool):
    """
    Get detailed invoice data from Oracle Database based on filters.
    Integrates with WinfoBots MCP Server.
    """
    name: str = "Invoice Data Tool"
    description: str = (
        "Get detailed invoice information based on filters like status, supplier_name, date, or date_range. "
        "Input should be a JSON string with optional filters: "
        "{\"status\": \"Created\", \"supplier_name\": \"ABC Corp\", \"date_range\": \"this_week\"}. "
        "Returns a list of invoices with HEADER_ID, INVOICE_NUMBER, SUPPLIER_NAME, INVOICE_DATE, "
        "INVOICE_AMOUNT, and STATUS. Supported date_ranges: today, yesterday, this_week, last_week, "
        "this_month, last_month, last_7_days, last_30_days, last_90_days, or custom range."
    )
    
    def _run(self, filters_json: str) -> str:
        """Get invoice data from Oracle DB"""
        logger.info(f"[WinfoBotsInvoiceDataTool] Called with input: {filters_json}")
        try:
            # Parse JSON filters
            filters = json.loads(filters_json) if filters_json and filters_json != '{}' else {}
            
            # Extract parameters
            status = filters.get('status')
            supplier_name = filters.get('supplier_name')
            date = filters.get('date')
            date_range = filters.get('date_range')
            
            # Call MCP server function
            invoices = get_invoices(
                status=status,
                supplier_name=supplier_name,
                date=date,
                date_range=date_range
            )
            
            if isinstance(invoices, str):
                # Error response from MCP server
                return invoices
            
            if not invoices:
                return "No invoices found matching the specified filters."
            
            # Format results
            result = f"Found {len(invoices)} invoices:\n\n"
            for i, invoice in enumerate(invoices[:10], 1):  # Limit to 10 results for readability
                result += f"Invoice {i}:\n"
                result += f"  - Invoice Number: {invoice.get('INVOICE_NUMBER', 'N/A')}\n"
                result += f"  - Supplier: {invoice.get('SUPPLIER_NAME', 'N/A')}\n"
                result += f"  - Date: {invoice.get('INVOICE_DATE', 'N/A')}\n"
                result += f"  - Amount: {invoice.get('INVOICE_AMOUNT', 'N/A')}\n"
                result += f"  - Status: {invoice.get('STATUS', 'N/A')}\n"
                result += f"  - Header ID: {invoice.get('HEADER_ID', 'N/A')}\n\n"
            
            if len(invoices) > 10:
                result += f"... and {len(invoices) - 10} more invoices.\n"
            
            return result
            
        except json.JSONDecodeError as e:
            error_response = {
                "error": "Invalid JSON format",
                "exception": str(e),
                "input_received": filters_json,
                "developer_note": "Input must be valid JSON with optional filters"
            }
            logger.error(f"[WinfoBotsInvoiceDataTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)
        except Exception as e:
            error_response = {
                "error": "WinfoBotsInvoiceDataTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "input_received": filters_json,
                "developer_note": "Check Oracle DB connection and filter format"
            }
            logger.error(f"[WinfoBotsInvoiceDataTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class WinfoBotsErrorMessagesTool(BaseTool):
    """
    Get error messages for a specific process from Oracle Database.
    Integrates with WinfoBots MCP Server.
    """
    name: str = "Error Messages Tool"
    description: str = (
        "Get error messages for a specific process and ID from the Oracle Database. "
        "Input should be a JSON string with process_name and id: "
        "{\"process_name\": \"Invoice Processing\", \"id\": 12345}. "
        "Returns all error messages associated with the process."
    )
    
    def _run(self, params_json: str) -> str:
        """Get error messages from Oracle DB"""
        logger.info(f"[WinfoBotsErrorMessagesTool] Called with input: {params_json}")
        try:
            # Parse JSON parameters
            params = json.loads(params_json)
            
            # Extract required parameters
            process_name = params.get('process_name')
            process_id = params.get('id')
            
            if not process_name or not process_id:
                return json.dumps({
                    "error": "Missing required parameters",
                    "required": ["process_name", "id"],
                    "received": params,
                    "developer_note": "Both process_name and id are required"
                })
            
            # Call MCP server function
            errors = get_error_messages(process_name=process_name, id=int(process_id))
            
            return f"Error messages for process '{process_name}' (ID: {process_id}):\n{errors}"
            
        except json.JSONDecodeError as e:
            error_response = {
                "error": "Invalid JSON format",
                "exception": str(e),
                "input_received": params_json,
                "developer_note": "Input must be valid JSON with process_name and id"
            }
            logger.error(f"[WinfoBotsErrorMessagesTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)
        except Exception as e:
            error_response = {
                "error": "WinfoBotsErrorMessagesTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "input_received": params_json,
                "developer_note": "Check Oracle DB connection and parameters"
            }
            logger.error(f"[WinfoBotsErrorMessagesTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class WinfoBotsApproveInvoiceTool(BaseTool):
    """
    Approve an invoice by updating its status in Oracle Database.
    Integrates with WinfoBots MCP Server.
    """
    name: str = "Approve Invoice Tool"
    description: str = (
        "Approve an invoice by setting its status to 'PENDING CREATION' in the Oracle Database. "
        "Input should be a JSON string with either id or invoice_number: "
        "{\"id\": 12345} or {\"invoice_number\": \"INV-001\"}. "
        "Returns success or error message."
    )
    
    def _run(self, params_json: str) -> str:
        """Approve invoice in Oracle DB"""
        logger.info(f"[WinfoBotsApproveInvoiceTool] Called with input: {params_json}")
        try:
            # Parse JSON parameters
            params = json.loads(params_json)
            
            # Extract parameters
            invoice_id = params.get('id')
            invoice_number = params.get('invoice_number')
            
            if not invoice_id and not invoice_number:
                return json.dumps({
                    "error": "Missing required parameters",
                    "required": "Either 'id' or 'invoice_number' must be provided",
                    "received": params,
                    "developer_note": "At least one identifier is required"
                })
            
            # Call MCP server function
            result = approve_invoice(id=invoice_id, invoice_number=invoice_number)
            
            return result
            
        except json.JSONDecodeError as e:
            error_response = {
                "error": "Invalid JSON format",
                "exception": str(e),
                "input_received": params_json,
                "developer_note": "Input must be valid JSON with id or invoice_number"
            }
            logger.error(f"[WinfoBotsApproveInvoiceTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)
        except Exception as e:
            error_response = {
                "error": "WinfoBotsApproveInvoiceTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "input_received": params_json,
                "developer_note": "Check Oracle DB connection and parameters"
            }
            logger.error(f"[WinfoBotsApproveInvoiceTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)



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
    
    # Data Analyst - Uses WinfoBots MCP tools for real-time Oracle DB data
    agents['data_analyst'] = Agent(
        role=agents_config['data_analyst']['role'],
        goal=agents_config['data_analyst']['goal'],
        backstory=agents_config['data_analyst']['backstory'],
        tools=[
            tools['winfobots_invoice_count_tool'],
            tools['winfobots_invoice_data_tool'],
            tools['winfobots_error_messages_tool'],
            tools['winfobots_approve_invoice_tool']
        ],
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
    
    # Task 3: Database Query (Real-time data from Oracle using WinfoBots MCP)
    tasks.append(Task(
        description=tasks_config['mcp_query_task']['description'].format(
            customer_query=customer_query,
            classification_result="{classification_result}",
            entities="{entities}"
        ),
        expected_output=tasks_config['mcp_query_task']['expected_output'],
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
        
        # Initialize tools - RAG and WinfoBots MCP tools
        self.tools = {
            'rag_search_tool': RAGSearchTool(),
            'winfobots_invoice_count_tool': WinfoBotsInvoiceCountTool(),
            'winfobots_invoice_data_tool': WinfoBotsInvoiceDataTool(),
            'winfobots_error_messages_tool': WinfoBotsErrorMessagesTool(),
            'winfobots_approve_invoice_tool': WinfoBotsApproveInvoiceTool()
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
            # Log full exception details for debugging
            import traceback
            error_details = {
                "error_message": str(e),
                "exception_type": type(e).__name__,
                "traceback": traceback.format_exc(),
                "query": customer_query,
                "project_id": project_id
            }
            logger.error(f"CustomerSupportCrew.process_query failed with full details: {json.dumps(error_details, indent=2, default=str)}")
            
            return {
                "success": False,
                "error": str(e),
                "exception_type": type(e).__name__,
                "timestamp": datetime.now().isoformat(),
                "developer_note": "Check logs for full traceback and exception details"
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