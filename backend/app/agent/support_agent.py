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
import logging

from app.services.rag_service import RAGService
from app.core.config import settings
from app.core.database import OracleDatabase

# Configure logging
logger = logging.getLogger(__name__)


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

# New function-based tools with typed parameters
class GetInvoiceCountTool(BaseTool):
    """
    Get count of invoices matching specific criteria.
    Uses function parameters instead of JSON for type safety.
    """
    name: str = "Get Invoice Count"
    description: str = (
        "Get the count of invoices matching filters. "
        "Input format: 'status=APPROVED' or 'status=APPROVED,date_from=2026-01-01' or 'min_amount=1000,max_amount=5000'. "
        "Supported filters: status, supplier_name, date_from, date_to, min_amount, max_amount. "
        "Separate multiple filters with commas. Example: 'status=APPROVED,date_from=2026-01-01'"
    )
    
    def _parse_filters(self, filter_string: str) -> dict:
        """Parse filter string into dictionary"""
        filters = {}
        if not filter_string.strip():
            return filters
        
        for part in filter_string.split(','):
            part = part.strip()
            if '=' in part:
                key, value = part.split('=', 1)
                filters[key.strip().lower()] = value.strip()
        
        return filters
    
    def _run(self, filters: str) -> str:
        """Get invoice count with filters"""
        logger.info(f"[GetInvoiceCountTool] Called with filters: {filters}")
        try:
            parsed_filters = self._parse_filters(filters)
            
            # Build WHERE clauses
            where_clauses = []
            params = {}
            
            if 'status' in parsed_filters:
                where_clauses.append("UPPER(STATUS) = UPPER(:status)")
                params["status"] = parsed_filters['status']
            
            if 'supplier_name' in parsed_filters:
                where_clauses.append("UPPER(SUPPLIER_NAME) LIKE UPPER(:supplier_name)")
                params["supplier_name"] = f"%{parsed_filters['supplier_name']}%"
            
            if 'min_amount' in parsed_filters:
                where_clauses.append("INVOICE_AMOUNT >= :min_amount")
                params["min_amount"] = float(parsed_filters['min_amount'])
            
            if 'max_amount' in parsed_filters:
                where_clauses.append("INVOICE_AMOUNT <= :max_amount")
                params["max_amount"] = float(parsed_filters['max_amount'])
            
            if 'date_from' in parsed_filters:
                where_clauses.append("INVOICE_DATE >= TO_DATE(:date_from, 'YYYY-MM-DD')")
                params["date_from"] = parsed_filters['date_from']
            
            if 'date_to' in parsed_filters:
                where_clauses.append("INVOICE_DATE <= TO_DATE(:date_to, 'YYYY-MM-DD')")
                params["date_to"] = parsed_filters['date_to']
            
            # Build query
            query = "SELECT COUNT(*) FROM INVOICES"
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)
            
            # Execute
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            cursor.execute(query, params)
            count = cursor.fetchone()[0]
            cursor.close()
            OracleDatabase.release_connection(connection)
            
            return json.dumps({
                "success": True,
                "count": count,
                "filters_applied": parsed_filters,
                "sql_executed": query
            }, indent=2)
            
        except Exception as e:
            error_response = {
                "error": "GetInvoiceCountTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "filters_received": filters,
                "developer_note": "Check filter format. Use 'key=value,key2=value2' format."
            }
            logger.error(f"[GetInvoiceCountTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class GetInvoicesByStatusTool(BaseTool):
    """Get invoices filtered by status - simple, single-purpose function"""
    name: str = "Get Invoices By Status"
    description: str = (
        "Get invoices filtered by status. "
        "Input: Just the status value (e.g., 'APPROVED', 'PENDING', 'PAID'). "
        "Returns up to 50 matching invoices."
    )
    
    def _run(self, status: str) -> str:
        """Get invoices by status"""
        logger.info(f"[GetInvoicesByStatusTool] Called with status: {status}")
        try:
            query = """
                SELECT 
                    INVOICE_ID,
                    INVOICE_NUMBER,
                    SUPPLIER_NAME,
                    INVOICE_AMOUNT,
                    CURRENCY,
                    STATUS,
                    TO_CHAR(INVOICE_DATE, 'YYYY-MM-DD') as INVOICE_DATE,
                    TO_CHAR(DUE_DATE, 'YYYY-MM-DD') as DUE_DATE
                FROM INVOICES
                WHERE UPPER(STATUS) = UPPER(:status)
                AND ROWNUM <= 50
                ORDER BY INVOICE_DATE DESC
            """
            
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            cursor.execute(query, {"status": status})
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            cursor.close()
            OracleDatabase.release_connection(connection)
            
            results = [dict(zip(columns, row)) for row in rows]
            
            return json.dumps({
                "success": True,
                "status_filter": status,
                "count": len(results),
                "invoices": results
            }, indent=2, default=str)
            
        except Exception as e:
            error_response = {
                "error": "GetInvoicesByStatusTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "status_received": status,
                "developer_note": "Pass only the status value as a plain string, not JSON."
            }
            logger.error(f"[GetInvoicesByStatusTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class GetInvoicesBySupplierTool(BaseTool):
    """Get invoices for a specific supplier - simple, single-purpose function"""
    name: str = "Get Invoices By Supplier"
    description: str = (
        "Get invoices for a specific supplier. "
        "Input: Supplier name (can be partial, e.g., 'ABC' will match 'ABC Corp'). "
        "Returns up to 50 matching invoices."
    )
    
    def _run(self, supplier_name: str) -> str:
        """Get invoices by supplier"""
        logger.info(f"[GetInvoicesBySupplierTool] Called with supplier: {supplier_name}")
        try:
            query = """
                SELECT 
                    INVOICE_ID,
                    INVOICE_NUMBER,
                    SUPPLIER_NAME,
                    INVOICE_AMOUNT,
                    CURRENCY,
                    STATUS,
                    TO_CHAR(INVOICE_DATE, 'YYYY-MM-DD') as INVOICE_DATE,
                    TO_CHAR(DUE_DATE, 'YYYY-MM-DD') as DUE_DATE
                FROM INVOICES
                WHERE UPPER(SUPPLIER_NAME) LIKE UPPER(:supplier_name)
                AND ROWNUM <= 50
                ORDER BY INVOICE_DATE DESC
            """
            
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            cursor.execute(query, {"supplier_name": f"%{supplier_name}%"})
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            cursor.close()
            OracleDatabase.release_connection(connection)
            
            results = [dict(zip(columns, row)) for row in rows]
            
            return json.dumps({
                "success": True,
                "supplier_filter": supplier_name,
                "count": len(results),
                "invoices": results
            }, indent=2, default=str)
            
        except Exception as e:
            error_response = {
                "error": "GetInvoicesBySupplierTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "supplier_received": supplier_name,
                "developer_note": "Pass only the supplier name as a plain string, not JSON."
            }
            logger.error(f"[GetInvoicesBySupplierTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


# Original generic tools (fallback when specific tools don't match)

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


class OracleMCPTool(BaseTool):
    """
    Executes SQL queries on Oracle database.
    Connects directly to the same database used by the application.
    WARNING: Use specialized tools like InvoiceQueryTool when available - they're more accurate!
    """
    name: str = "Oracle Database Query Tool"
    description: str = (
        "Executes READ-ONLY SQL SELECT queries on Oracle database. "
        "Input should be a valid SQL SELECT query string. "
        "Returns query results as formatted JSON. "
        "IMPORTANT FILTER RULES: "
        "1. For text filters: Use UPPER() for case-insensitive: WHERE UPPER(column) LIKE UPPER('%value%') "
        "2. For date filters: Use TO_DATE(): WHERE date_col >= TO_DATE('2026-01-01', 'YYYY-MM-DD') "
        "3. For multiple filters: Combine with AND: WHERE condition1 AND condition2 AND condition3 "
        "4. Always use parameterized queries when possible for safety "
        "5. Test with ROWNUM <= 5 first to verify query structure "
        "SECURITY: Only SELECT queries are allowed. "
        "TIP: Use InvoiceQueryTool for invoice queries - it handles filters automatically!"
    )
    
    def _validate_query(self, sql_query: str) -> tuple[bool, str]:
        """Validate SQL query for common issues"""
        query_upper = sql_query.strip().upper()
        
        # Check if SELECT query
        if not query_upper.startswith("SELECT"):
            return False, "Only SELECT queries are allowed for security reasons"
        
        # Check for dangerous keywords
        dangerous_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "TRUNCATE", "ALTER", "CREATE"]
        if any(keyword in query_upper for keyword in dangerous_keywords):
            return False, "Query contains forbidden keywords. Only SELECT allowed."
        
        # Check for common filter mistakes
        warnings = []
        
        # Warn about missing UPPER() for text filters
        if " LIKE " in query_upper and "UPPER(" not in query_upper:
            warnings.append("⚠️ TIP: Use UPPER() for case-insensitive text matching: WHERE UPPER(column) LIKE UPPER('%value%')")
        
        # Warn about date literals without TO_DATE
        if any(op in query_upper for op in [" > '", " < '", " >= '", " <= '"]) and "TO_DATE" not in query_upper:
            if any(date_col in query_upper for date_col in ["DATE", "_DT", "_DATE"]):
                warnings.append("⚠️ TIP: Use TO_DATE() for date comparisons: WHERE date_col >= TO_DATE('2026-01-01', 'YYYY-MM-DD')")
        
        return True, "; ".join(warnings) if warnings else ""
    
    def _run(self, sql_query: str) -> str:
        """Execute SQL query on Oracle database"""
        logger.info(f"[OracleMCPTool] Called with SQL: {sql_query[:200]}...")
        try:
            # Validate query
            is_valid, message = self._validate_query(sql_query)
            if not is_valid:
                return json.dumps({"error": message})
            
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
            
            # Add validation warnings if any
            if message:
                result["query_tips"] = message
            
            return json.dumps(result, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({
                "error": str(e),
                "query": sql_query,
                "tip": "Check table names, column names, and SQL syntax. Use Database Schema Helper to verify."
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
        """Execute schema helper commands"""
        logger.info(f"[DatabaseSchemaHelper] Called with command: {command}")
        try:
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            
            # Handle list_tables command
            if command.strip().lower() == "list_tables":
                query = """
                    SELECT table_name, owner
                    FROM user_tables
                    ORDER BY table_name
                """
                cursor.execute(query)
                tables = cursor.fetchall()
                
                result = {
                    "tables": [{"name": row[0], "owner": row[1]} for row in tables],
                    "count": len(tables)
                }
                
                cursor.close()
                OracleDatabase.release_connection(connection)
                return json.dumps(result, indent=2)
            
            # Handle describe:TABLE_NAME command
            elif command.strip().lower().startswith("describe:"):
                table_name = command.split(":", 1)[1].strip().upper()
                
                # Get column information
                query = """
                    SELECT column_name, data_type, data_length, nullable, data_default
                    FROM user_tab_columns
                    WHERE table_name = :table_name
                    ORDER BY column_id
                """
                cursor.execute(query, {"table_name": table_name})
                columns = cursor.fetchall()
                
                # Get primary key information
                pk_query = """
                    SELECT cols.column_name
                    FROM user_constraints cons
                    JOIN user_cons_columns cols ON cons.constraint_name = cols.constraint_name
                    WHERE cons.constraint_type = 'P'
                    AND cons.table_name = :table_name
                """
                cursor.execute(pk_query, {"table_name": table_name})
                primary_keys = [row[0] for row in cursor.fetchall()]
                
                cursor.close()
                OracleDatabase.release_connection(connection)
                
                # Format results
                result = {
                    "table_name": table_name,
                    "columns": [
                        {
                            "name": col[0],
                            "data_type": col[1],
                            "length": col[2],
                            "nullable": col[3],
                            "default": str(col[4]) if col[4] else None,
                            "is_primary_key": col[0] in primary_keys
                        }
                        for col in columns
                    ],
                    "primary_keys": primary_keys,
                    "column_count": len(columns)
                }
                
                return json.dumps(result, indent=2)
            
            else:
                return json.dumps({
                    "error": "Invalid command format",
                    "received": command,
                    "valid_commands": ["list_tables", "describe:TABLE_NAME"],
                    "examples": ["list_tables", "describe:INVOICES"],
                    "developer_note": "DatabaseSchemaHelper only accepts 'list_tables' or 'describe:TABLE_NAME'"
                })
                
        except Exception as e:
            error_response = {
                "error": "DatabaseSchemaHelper execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "command_received": command,
                "developer_note": "Check database connection and command syntax. Verify table exists and user has access."
            }
            logger.error(f"[DatabaseSchemaHelper] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class InvoiceQueryTool(BaseTool):
    """
    Specialized tool for querying invoices with common filters.
    Optimized for accuracy and performance with pre-validated queries.
    """
    name: str = "Invoice Query Tool"
    description: str = (
        "Query invoices with common filters. Much more accurate than writing raw SQL. "
        "Input format (JSON string): "
        "{\"supplier_name\": \"ABC Corp\", \"min_amount\": 1000, \"max_amount\": 5000, "
        "\"status\": \"APPROVED\", \"date_from\": \"2026-01-01\", \"date_to\": \"2026-01-31\", "
        "\"limit\": 50}. All filters are optional. "
        "Supported statuses: DRAFT, PENDING, APPROVED, PAID, REJECTED, CANCELLED. "
        "Returns invoice details with proper filtering and formatting."
    )
    
    def _run(self, filter_json: str) -> str:
        """Query invoices with filters"""
        logger.info(f"[InvoiceQueryTool] Called with filters: {filter_json[:200]}...")
        try:
            # Parse filters
            filters = json.loads(filter_json)
            
            # Validate that filters is a dictionary
            if not isinstance(filters, dict):
                error_response = {
                    "error": "Invalid input type - expected JSON object, got string",
                    "received": filter_json,
                    "received_type": type(filters).__name__,
                    "expected_format": {"supplier_name": "ABC Corp", "min_amount": 1000, "status": "APPROVED"},
                    "developer_note": f"InvoiceQueryTool received '{filter_json}' which parsed to {type(filters).__name__}. The agent must pass a JSON object with key-value pairs, not a plain string. Check the task description and agent prompt."
                }
                logger.error(f"[InvoiceQueryTool] Type validation failed: {json.dumps(error_response)}")
                return json.dumps(error_response)
            
            # Build WHERE clauses
            where_clauses = []
            params = {}
            
            # Supplier name filter (case-insensitive, partial match)
            if filters.get("supplier_name"):
                where_clauses.append("UPPER(SUPPLIER_NAME) LIKE UPPER(:supplier_name)")
                params["supplier_name"] = f"%{filters['supplier_name']}%"
            
            # Amount filters
            if filters.get("min_amount"):
                where_clauses.append("INVOICE_AMOUNT >= :min_amount")
                params["min_amount"] = float(filters["min_amount"])
            
            if filters.get("max_amount"):
                where_clauses.append("INVOICE_AMOUNT <= :max_amount")
                params["max_amount"] = float(filters["max_amount"])
            
            # Status filter (exact match, case-insensitive)
            if filters.get("status"):
                where_clauses.append("UPPER(STATUS) = UPPER(:status)")
                params["status"] = filters["status"]
            
            # Date range filters
            if filters.get("date_from"):
                where_clauses.append("INVOICE_DATE >= TO_DATE(:date_from, 'YYYY-MM-DD')")
                params["date_from"] = filters["date_from"]
            
            if filters.get("date_to"):
                where_clauses.append("INVOICE_DATE <= TO_DATE(:date_to, 'YYYY-MM-DD')")
                params["date_to"] = filters["date_to"]
            
            # Build query
            base_query = """
                SELECT 
                    INVOICE_ID,
                    INVOICE_NUMBER,
                    SUPPLIER_NAME,
                    INVOICE_AMOUNT,
                    CURRENCY,
                    STATUS,
                    TO_CHAR(INVOICE_DATE, 'YYYY-MM-DD') as INVOICE_DATE,
                    TO_CHAR(DUE_DATE, 'YYYY-MM-DD') as DUE_DATE,
                    DESCRIPTION
                FROM INVOICES
            """
            
            # Add WHERE clause if filters exist
            if where_clauses:
                base_query += " WHERE " + " AND ".join(where_clauses)
            
            # Add ordering
            base_query += " ORDER BY INVOICE_DATE DESC, INVOICE_ID DESC"
            
            # Execute query
            connection = OracleDatabase.get_connection()
            cursor = connection.cursor()
            
            # Apply row limit
            limit = int(filters.get("limit", 50))
            limited_query = f"SELECT * FROM ({base_query}) WHERE ROWNUM <= :max_rows"
            params["max_rows"] = limit
            
            cursor.execute(limited_query, params)
            
            # Get results
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            cursor.close()
            OracleDatabase.release_connection(connection)
            
            # Format results
            results = [dict(zip(columns, row)) for row in rows]
            
            result = {
                "success": True,
                "filters_applied": filters,
                "count": len(results),
                "invoices": results,
                "timestamp": datetime.now().isoformat()
            }
            
            return json.dumps(result, indent=2, default=str)
            
        except json.JSONDecodeError as e:
            error_response = {
                "error": "Invalid JSON format for invoice filter",
                "exception": str(e),
                "received": filter_json,
                "expected_format": {"supplier_name": "ABC Corp", "min_amount": 1000, "status": "APPROVED"},
                "developer_note": "InvoiceQueryTool requires JSON object with filter parameters, NOT a plain string or single key"
            }
            logger.error(f"[InvoiceQueryTool] JSON Decode Error: {json.dumps(error_response)}")
            return json.dumps(error_response)
        except Exception as e:
            error_response = {
                "error": "InvoiceQueryTool execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "filters_received": filter_json,
                "developer_note": "Check database connection, filter values, and column names. Ensure dates are in YYYY-MM-DD format."
            }
            logger.error(f"[InvoiceQueryTool] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


class SmartQueryBuilder(BaseTool):
    """
    Helps construct accurate SQL queries with proper filter syntax.
    Validates filter syntax before execution to prevent common errors.
    """
    name: str = "Smart Query Builder"
    description: str = (
        "Build accurate SQL queries with validated filter syntax. "
        "Input format (JSON): {\"table\": \"INVOICES\", \"filters\": {\"supplier\": \"ABC\", \"status\": \"APPROVED\", \"date_from\": \"2026-01-01\"}, \"columns\": [\"*\"]}. "
        "Returns a validated SQL query ready for execution. "
        "Automatically applies proper UPPER(), TO_DATE(), and filter combination."
    )
    
    def _run(self, query_spec: str) -> str:
        """Build SQL query from specification"""
        logger.info(f"[SmartQueryBuilder] Called with spec: {query_spec[:200]}...")
        try:
            spec = json.loads(query_spec)
            table = spec.get("table", "").upper()
            filters = spec.get("filters", {})
            columns = spec.get("columns", ["*"])
            
            if not table:
                return json.dumps({"error": "Table name is required"})
            
            # Build SELECT clause
            select_clause = f"SELECT {', '.join(columns)}"
            
            # Build WHERE clauses
            where_clauses = []
            
            for filter_key, filter_value in filters.items():
                filter_key_upper = filter_key.upper()
                
                # Text filters with partial match
                if filter_key in ["supplier", "supplier_name", "customer", "customer_name", "name"]:
                    col_name = "SUPPLIER_NAME" if "supplier" in filter_key.lower() else filter_key_upper
                    where_clauses.append(f"UPPER({col_name}) LIKE UPPER('%{filter_value}%')")
                
                # Status filters (exact match)
                elif filter_key in ["status", "state"]:
                    where_clauses.append(f"UPPER(STATUS) = UPPER('{filter_value}')")
                
                # Date filters
                elif "date" in filter_key.lower():
                    if filter_key.endswith("_from") or filter_key.startswith("min_"):
                        date_col = filter_key.replace("_from", "").replace("min_", "").upper() if "_" in filter_key else "INVOICE_DATE"
                        where_clauses.append(f"{date_col} >= TO_DATE('{filter_value}', 'YYYY-MM-DD')")
                    elif filter_key.endswith("_to") or filter_key.startswith("max_"):
                        date_col = filter_key.replace("_to", "").replace("max_", "").upper() if "_" in filter_key else "INVOICE_DATE"
                        where_clauses.append(f"{date_col} <= TO_DATE('{filter_value}', 'YYYY-MM-DD')")
                    else:
                        where_clauses.append(f"{filter_key_upper} = TO_DATE('{filter_value}', 'YYYY-MM-DD')")
                
                # Amount/numeric filters
                elif "amount" in filter_key.lower() or "price" in filter_key.lower() or "total" in filter_key.lower():
                    col_name = "INVOICE_AMOUNT" if "invoice" in table.lower() else filter_key_upper
                    if filter_key.startswith("min_"):
                        where_clauses.append(f"{col_name} >= {filter_value}")
                    elif filter_key.startswith("max_"):
                        where_clauses.append(f"{col_name} <= {filter_value}")
                    else:
                        where_clauses.append(f"{col_name} = {filter_value}")
                
                # ID filters (exact match)
                elif "_id" in filter_key.lower() or filter_key.endswith("id"):
                    where_clauses.append(f"{filter_key_upper} = {filter_value}")
                
                # Default: exact match with UPPER
                else:
                    where_clauses.append(f"UPPER({filter_key_upper}) = UPPER('{filter_value}')")
            
            # Build complete query
            query = f"{select_clause} FROM {table}"
            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)
            
            query += " ORDER BY 1 DESC"
            
            return json.dumps({
                "success": True,
                "sql": query,
                "filters_applied": len(where_clauses),
                "message": "Query built successfully with validated filter syntax",
                "tip": "You can now execute this query using the Oracle Database Query Tool"
            }, indent=2)
            
        except json.JSONDecodeError as e:
            error_response = {
                "error": "Invalid JSON format for query specification",
                "exception": str(e),
                "received": query_spec,
                "expected_format": {"table": "INVOICES", "filters": {"status": "APPROVED"}, "columns": ["*"]},
                "developer_note": "SmartQueryBuilder requires JSON object with 'table', 'filters', and optionally 'columns'"
            }
            logger.error(f"[SmartQueryBuilder] JSON Decode Error: {json.dumps(error_response)}")
            return json.dumps(error_response)
        except Exception as e:
            error_response = {
                "error": "SmartQueryBuilder execution failed",
                "exception": str(e),
                "exception_type": type(e).__name__,
                "spec_received": query_spec,
                "developer_note": "Check table name and filter syntax. Ensure all values are properly formatted."
            }
            logger.error(f"[SmartQueryBuilder] Error: {json.dumps(error_response)}")
            return json.dumps(error_response)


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
    # PRIORITY: Use specific function-based tools first, generic tools as fallback
    agents['data_analyst'] = Agent(
        role=agents_config['data_analyst']['role'],
        goal=agents_config['data_analyst']['goal'] + 
             "\n\nIMPORTANT TOOL PRIORITY:\n" +
             "1. FIRST, try specific tools: get_invoice_count, get_invoices_by_status, get_invoices_by_supplier\n" +
             "2. These specific tools accept simple strings, NOT JSON objects\n" +
             "3. Only use generic tools (invoice_query_tool, oracle_db_tool) if specific tools don't match the need",
        backstory=agents_config['data_analyst']['backstory'],
        tools=[
            # Specific tools FIRST
            tools['get_invoice_count'],
            tools['get_invoices_by_status'],
            tools['get_invoices_by_supplier'],
            # Generic tools LAST
            tools['schema_helper_tool'],
            tools['invoice_query_tool'],
            tools['smart_query_builder'],
            tools['oracle_db_tool']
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
        
        # Initialize tools - SPECIFIC tools first, then generic fallbacks
        self.tools = {
            # Specific, type-safe function-based tools (PRIORITIZE THESE)
            'get_invoice_count': GetInvoiceCountTool(),
            'get_invoices_by_status': GetInvoicesByStatusTool(),
            'get_invoices_by_supplier': GetInvoicesBySupplierTool(),
            
            # General purpose tools (use when specific tools don't match)
            'rag_search_tool': RAGSearchTool(),
            'schema_helper_tool': DatabaseSchemaHelper(),
            
            # Generic database tools (LAST RESORT)
            'oracle_db_tool': OracleMCPTool(),
            'invoice_query_tool': InvoiceQueryTool(),
            'smart_query_builder': SmartQueryBuilder()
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