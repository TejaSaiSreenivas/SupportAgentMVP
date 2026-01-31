"""
Oracle Database MCP Server with Redis-based Semantic Schema and FAQ Caching
Exposes Oracle database operations as MCP tools for AI agents.
Uses the same database connection as the main application.

Features:
- Redis-based semantic schema cache with business context
- Redis-based FAQ query cache for repeated questions
- Smart SQL generation with LLM integration
"""

import os
import json
import logging
from typing import Annotated, List, Dict, Optional
from pathlib import Path
from fastmcp import FastMCP

from app.core.database import OracleDatabase
from app.mcp.cache_manager import CacheManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP(
    name="oracle-database-server",
    dependencies=["oracledb", "redis"]
)

# ============================================================================
# CONFIGURATION
# ============================================================================

# Default configuration
DEFAULT_CONFIG = {
    "date_filter_templates": {
        "today": "TRUNC({col}) = TRUNC(SYSDATE)",
        "yesterday": "TRUNC({col}) = TRUNC(SYSDATE - 1)",
        "last_week": "{col} >= SYSDATE - 7",
        "this_week": "{col} >= TRUNC(SYSDATE, 'IW')",
        "this_month": "TRUNC({col}, 'MM') = TRUNC(SYSDATE, 'MM')",
        "last_month": "TRUNC({col}, 'MM') = TRUNC(ADD_MONTHS(SYSDATE, -1), 'MM')",
        "last_30_days": "{col} >= SYSDATE - 30",
        "last_90_days": "{col} >= SYSDATE - 90",
        "this_quarter": "TRUNC({col}, 'Q') = TRUNC(SYSDATE, 'Q')",
        "last_quarter": "TRUNC({col}, 'Q') = TRUNC(ADD_MONTHS(SYSDATE, -3), 'Q')",
        "this_year": "TRUNC({col}, 'YYYY') = TRUNC(SYSDATE, 'YYYY')",
        "last_year": "TRUNC({col}, 'YYYY') = TRUNC(ADD_MONTHS(SYSDATE, -12), 'YYYY')"
    },
    "default_filters": {
        "INVOICES": "STATUS == 'INVOICE CREATED' OR STATUS == 'MISSING INFORMATION' OR STATUS == 'PENDING APPROVAL' OR STATUS == 'INVOICE CREATION FAILED'",
    },
    "column_descriptions": {
        "STATUS": "Workflow state of the record (use UPPER() for case-insensitive)",
        "CREATED_DATE": "Record creation datetime (use TO_DATE() for filtering)",
        "UPDATED_DATE": "Last modification datetime (use TO_DATE() for filtering)",
        "ORG_ID": "Organization identifier for multi-tenant filtering",
        "CUSTOMER_ID": "Customer/account identifier",
        "AMOUNT": "Monetary value (use >= and <= for ranges)",
        "DELETED_FLAG": "Soft delete indicator (Y/N)",
        "SUPPLIER_NAME": "Supplier/vendor name (use UPPER() with LIKE for partial match)",
        "INVOICE_DATE": "Invoice date (use TO_DATE() for filtering)",
        "INVOICE_AMOUNT": "Invoice monetary value (use BETWEEN or >= and <= for ranges)",
        "DUE_DATE": "Payment due date (use TO_DATE() for filtering)"
    },
    "filter_best_practices": {
        "text_filters": {
            "description": "For text/string columns, use UPPER() for case-insensitive matching",
            "examples": [
                "Exact match: WHERE UPPER(STATUS) = UPPER('Approved')",
                "Partial match: WHERE UPPER(SUPPLIER_NAME) LIKE UPPER('%ABC%')",
                "Multiple values: WHERE UPPER(STATUS) IN (UPPER('Approved'), UPPER('Paid'))"
            ]
        },
        "date_filters": {
            "description": "For date columns, always use TO_DATE() function with proper format",
            "examples": [
                "Single date: WHERE INVOICE_DATE = TO_DATE('2026-01-15', 'YYYY-MM-DD')",
                "Date range: WHERE INVOICE_DATE BETWEEN TO_DATE('2026-01-01', 'YYYY-MM-DD') AND TO_DATE('2026-01-31', 'YYYY-MM-DD')",
                "After date: WHERE INVOICE_DATE >= TO_DATE('2026-01-01', 'YYYY-MM-DD')",
                "Before date: WHERE INVOICE_DATE < TO_DATE('2026-02-01', 'YYYY-MM-DD')"
            ]
        },
        "numeric_filters": {
            "description": "For numeric columns, use comparison operators or BETWEEN",
            "examples": [
                "Range: WHERE INVOICE_AMOUNT BETWEEN 1000 AND 5000",
                "Minimum: WHERE INVOICE_AMOUNT >= 1000",
                "Maximum: WHERE INVOICE_AMOUNT <= 5000",
                "Exact: WHERE INVOICE_AMOUNT = 1500"
            ]
        },
        "combining_filters": {
            "description": "Combine multiple filters using AND (not separate queries)",
            "examples": [
                "Multiple filters: WHERE UPPER(STATUS) = UPPER('Approved') AND INVOICE_DATE >= TO_DATE('2026-01-01', 'YYYY-MM-DD') AND INVOICE_AMOUNT >= 1000",
                "Complex logic: WHERE (UPPER(STATUS) IN (UPPER('Approved'), UPPER('Paid'))) AND INVOICE_DATE >= TO_DATE('2026-01-01', 'YYYY-MM-DD')"
            ]
        }
    },
    "cache_settings": {
        "semantic_schema_ttl_seconds": 3600,
        "faq_cache_ttl_seconds": 3600,
        "similarity_threshold": 0.85,
        "max_enum_values": 50
    },
    "redis": {
        "host": "localhost",
        "port": 5540,
        "db": 0,
        "password": None
    }
}

# Load config from file if exists
CONFIG_PATH = Path(__file__).parent / "mcp_config.json"
CONFIG = DEFAULT_CONFIG.copy()
if CONFIG_PATH.exists():
    try:
        with open(CONFIG_PATH, 'r') as f:
            file_config = json.load(f)
            CONFIG.update(file_config)
        logger.info(f"Loaded configuration from {CONFIG_PATH}")
    except Exception as e:
        logger.warning(f"Failed to load config from {CONFIG_PATH}: {e}. Using defaults.")
else:
    logger.info("No mcp_config.json found, using default configuration")

# Initialize cache manager
cache_settings = CONFIG.get("cache_settings", {})
redis_config = CONFIG.get("redis", {})
cache_manager = CacheManager(
    host=redis_config.get("host", "localhost"),
    port=redis_config.get("port", 6379),
    db=redis_config.get("db", 0),
    password=redis_config.get("password"),
    schema_ttl=cache_settings.get("semantic_schema_ttl_seconds", 3600),
    faq_ttl=cache_settings.get("faq_cache_ttl_seconds", 3600),
    similarity_threshold=cache_settings.get("similarity_threshold", 0.85)
)

MAX_ENUM_VALUES = cache_settings.get("max_enum_values", 50)


# ============================================================================
# SCHEMA DISCOVERY UTILITIES
# ============================================================================

def discover_enum_values(table_name: str, column_name: str, max_values: int = 50) -> List[str]:
    """Discover valid values for enum-like columns"""
    try:
        conn = OracleDatabase.get_connection()
        cursor = conn.cursor()
        
        query = f"""
            SELECT DISTINCT {column_name}
            FROM {table_name}
            WHERE {column_name} IS NOT NULL
            AND ROWNUM <= :max_values
            ORDER BY {column_name}
        """
        cursor.execute(query, {"max_values": max_values})
        
        values = [row[0] for row in cursor.fetchall()]
        
        cursor.close()
        OracleDatabase.release_connection(conn)
        
        return values
        
    except Exception as e:
        logger.warning(f"Failed to discover enum values for {table_name}.{column_name}: {e}")
        return []


def build_semantic_schema(tables: List[str]) -> Dict:
    """Build enriched schema with business context"""
    schema_data = {}
    
    for table_name in tables:
        table_name = table_name.upper()
        
        try:
            conn = OracleDatabase.get_connection()
            cursor = conn.cursor()
            
            # Get column information
            query = """
                SELECT column_name, data_type, nullable, data_default
                FROM user_tab_columns
                WHERE table_name = :table_name
                ORDER BY column_id
            """
            cursor.execute(query, {"table_name": table_name})
            columns_info = cursor.fetchall()
            
            cursor.close()
            OracleDatabase.release_connection(conn)
            
            columns = []
            for col_name, data_type, nullable, default_val in columns_info:
                column_info = {
                    "name": col_name,
                    "type": data_type,
                    "nullable": nullable == 'Y',
                    "default": default_val,
                    "description": CONFIG["column_descriptions"].get(col_name, "")
                }
                
                # Add valid values for potential enum columns
                if data_type in ('VARCHAR2', 'CHAR') and 'STATUS' in col_name.upper():
                    valid_values = discover_enum_values(table_name, col_name, MAX_ENUM_VALUES)
                    if valid_values:
                        column_info["valid_values"] = valid_values
                
                # Add filter examples for date columns
                if 'DATE' in data_type or 'TIMESTAMP' in data_type:
                    column_info["filter_examples"] = {
                        name: template.format(col=col_name)
                        for name, template in CONFIG["date_filter_templates"].items()
                    }
                
                columns.append(column_info)
            
            schema_data[table_name] = {
                "columns": columns,
                "common_filters": CONFIG["default_filters"].get(table_name, ""),
                "filter_best_practices": CONFIG.get("filter_best_practices", {}),
                "metadata": {
                    "column_count": len(columns),
                    "table_name": table_name,
                    "tips": [
                        "Always use UPPER() for case-insensitive text matching",
                        "Always use TO_DATE() for date comparisons",
                        "Combine multiple filters with AND in a single WHERE clause",
                        "Test with ROWNUM <= 5 first for complex queries"
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to build schema for {table_name}: {e}")
            schema_data[table_name] = {"error": str(e)}
    
    return schema_data


# ============================================================================
# MCP TOOLS - EXISTING (PRESERVED)
# ============================================================================

@mcp.tool()
def list_tables(schema: Annotated[str, "Schema name (owner)"] = None) -> str:
    """
    List all tables in the Oracle database.
    If schema is provided, lists tables for that schema only.
    """
    try:
        conn = OracleDatabase.get_connection()
        cursor = conn.cursor()
        
        if schema:
            query = """
                SELECT table_name, owner
                FROM all_tables
                WHERE owner = :schema
                ORDER BY table_name
            """
            cursor.execute(query, {"schema": schema.upper()})
        else:
            query = """
                SELECT table_name, owner
                FROM user_tables
                ORDER BY table_name
            """
            cursor.execute(query)
        
        tables = cursor.fetchall()
        cursor.close()
        OracleDatabase.release_connection(conn)
        
        result = {
            "tables": [{"name": row[0], "owner": row[1]} for row in tables],
            "count": len(tables)
        }
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logger.error(f"Error listing tables: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def describe_table(
    table_name: Annotated[str, "Name of the table to describe"],
    schema: Annotated[str, "Schema name (optional)"] = None
) -> str:
    """
    Get detailed information about a table including columns, data types, and constraints.
    """
    try:
        conn = OracleDatabase.get_connection()
        cursor = conn.cursor()
        
        # Get column information
        if schema:
            query = """
                SELECT column_name, data_type, data_length, nullable, data_default
                FROM all_tab_columns
                WHERE table_name = :table_name AND owner = :schema
                ORDER BY column_id
            """
            cursor.execute(query, {"table_name": table_name.upper(), "schema": schema.upper()})
        else:
            query = """
                SELECT column_name, data_type, data_length, nullable, data_default
                FROM user_tab_columns
                WHERE table_name = :table_name
                ORDER BY column_id
            """
            cursor.execute(query, {"table_name": table_name.upper()})
        
        columns = cursor.fetchall()
        
        # Get primary key information
        if schema:
            pk_query = """
                SELECT cols.column_name
                FROM all_constraints cons
                JOIN all_cons_columns cols ON cons.constraint_name = cols.constraint_name
                WHERE cons.constraint_type = 'P'
                AND cons.table_name = :table_name
                AND cons.owner = :schema
            """
            cursor.execute(pk_query, {"table_name": table_name.upper(), "schema": schema.upper()})
        else:
            pk_query = """
                SELECT cols.column_name
                FROM user_constraints cons
                JOIN user_cons_columns cols ON cons.constraint_name = cols.constraint_name
                WHERE cons.constraint_type = 'P'
                AND cons.table_name = :table_name
            """
            cursor.execute(pk_query, {"table_name": table_name.upper()})
        
        primary_keys = [row[0] for row in cursor.fetchall()]
        
        cursor.close()
        OracleDatabase.release_connection(conn)
        
        result = {
            "table": table_name.upper(),
            "schema": schema.upper() if schema else "USER",
            "columns": [
                {
                    "name": col[0],
                    "type": col[1],
                    "length": col[2],
                    "nullable": col[3] == 'Y',
                    "default": col[4],
                    "is_primary_key": col[0] in primary_keys
                }
                for col in columns
            ],
            "primary_keys": primary_keys
        }
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logger.error(f"Error describing table: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def execute_query(
    sql_query: Annotated[str, "SQL SELECT query to execute"],
    max_rows: Annotated[int, "Maximum number of rows to return (default 100)"] = 100
) -> str:
    """
    Execute a READ-ONLY SQL SELECT query safely.
    Returns results as JSON. Limited to SELECT statements only.
    """
    try:
        # Security: Only allow SELECT statements
        query_upper = sql_query.strip().upper()
        if not query_upper.startswith("SELECT"):
            return json.dumps({
                "error": "Only SELECT queries are allowed for security reasons"
            })
        
        # Check for dangerous keywords
        dangerous_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "TRUNCATE", "ALTER"]
        if any(keyword in query_upper for keyword in dangerous_keywords):
            return json.dumps({
                "error": "Query contains forbidden keywords. Only SELECT allowed."
            })
        
        conn = OracleDatabase.get_connection()
        cursor = conn.cursor()
        
        # Execute query with row limit
        cursor.execute(f"SELECT * FROM ({sql_query}) WHERE ROWNUM <= :max_rows", 
                      {"max_rows": max_rows})
        
        # Get column names
        columns = [desc[0] for desc in cursor.description]
        
        # Fetch results
        rows = cursor.fetchall()
        
        cursor.close()
        OracleDatabase.release_connection(conn)
        
        # Convert to list of dictionaries
        results = [dict(zip(columns, row)) for row in rows]
        
        result = {
            "columns": columns,
            "rows": results,
            "count": len(results),
            "truncated": len(results) == max_rows
        }
        
        return json.dumps(result, indent=2, default=str)  # default=str handles dates
        
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def get_table_stats(
    table_name: Annotated[str, "Name of the table"],
    schema: Annotated[str, "Schema name (optional)"] = None
) -> str:
    """
    Get statistics about a table including row count and size.
    """
    try:
        conn = OracleDatabase.get_connection()
        cursor = conn.cursor()
        
        # Get row count
        if schema:
            count_query = f"SELECT COUNT(*) FROM {schema}.{table_name}"
        else:
            count_query = f"SELECT COUNT(*) FROM {table_name}"
        
        cursor.execute(count_query)
        row_count = cursor.fetchone()[0]
        
        # Get table size from DBA views (if accessible)
        try:
            if schema:
                size_query = """
                    SELECT SUM(bytes)/1024/1024 as size_mb
                    FROM dba_segments
                    WHERE segment_name = :table_name
                    AND owner = :schema
                """
                cursor.execute(size_query, {"table_name": table_name.upper(), 
                             "schema": schema.upper()})
            else:
                size_query = """
                    SELECT SUM(bytes)/1024/1024 as size_mb
                    FROM user_segments
                    WHERE segment_name = :table_name
                """
                cursor.execute(size_query, {"table_name": table_name.upper()})
            
            size_result = cursor.fetchone()
            size_mb = size_result[0] if size_result and size_result[0] else 0
        except:
            size_mb = "N/A (insufficient privileges)"
        
        cursor.close()
        OracleDatabase.release_connection(conn)
        
        result = {
            "table": table_name.upper(),
            "schema": schema.upper() if schema else "USER",
            "row_count": row_count,
            "size_mb": size_mb
        }
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logger.error(f"Error getting table stats: {e}")
        return json.dumps({"error": str(e)})

# ============================================================================
# NEW SEMANTIC SCHEMA AND FAQ CACHING TOOLS
# ============================================================================

@mcp.tool()
def get_semantic_schema(
    tables: Annotated[List[str], "List of table names to get semantic schema for"]
) -> str:
    """
    Get enriched semantic schema for tables including:
    - Column descriptions and business context
    - Valid enum values discovered from data
    - Date filter templates
    - Relationships and constraints
    
    This provides LLMs with rich context for accurate SQL generation.
    Results are cached in Redis for 60 minutes to improve performance.
    """
    try:
        # Check cache
        cached_schema = cache_manager.get_semantic_schema(tables)
        if cached_schema:
            return json.dumps({
                "cached": True,
                "schema": cached_schema
            }, indent=2)
        
        # Build fresh schema
        logger.info(f"Building semantic schema for tables: {tables}")
        schema = build_semantic_schema(tables)
        
        # Cache it
        cache_manager.set_semantic_schema(tables, schema)
        
        return json.dumps({
            "cached": False,
            "schema": schema
        }, indent=2)
        
    except Exception as e:
        logger.error(f"Error getting semantic schema: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def run_query_with_context(
    natural_language_query: Annotated[str, "User's natural language question"],
    tables: Annotated[List[str], "Relevant tables for this query"] = None
) -> str:
    """
    Intelligent query execution with FAQ caching and semantic context.
    
    Workflow:
    1. Check FAQ cache for similar queries (returns cached result if found)
    2. If not cached, provides semantic schema + LLM prompt templates
    3. LLM generates SQL using provided context
    4. Executes SQL and returns results
    5. Caches the query-result pair for future use
    
    Returns either:
    - Cached query result (if similar query found)
    - Context for LLM to generate SQL (if new query)
    """
    try:
        # Check FAQ cache for similar queries
        similar_cached = cache_manager.find_similar_query(natural_language_query)
        
        if similar_cached:
            cached_entry = similar_cached["entry"]
            return json.dumps({
                "cache_hit": True,
                "similarity_score": similar_cached["score"],
                "original_query": cached_entry["original_query"],
                "sql_used": cached_entry["sql"],
                "result": cached_entry["result"],
                "cached_at": cached_entry.get("timestamp", 0),
                "hit_count": cached_entry.get("hit_count", 0)
            }, indent=2)
        
        # No cache hit - provide context for SQL generation
        logger.info(f"FAQ cache MISS for query: '{natural_language_query}'")
        
        # Get semantic schema if tables specified
        schema_context = {}
        if tables:
            schema_response = json.loads(get_semantic_schema(tables))
            if "schema" in schema_response:
                schema_context = schema_response["schema"]
        
        # Provide LLM generation context
        context = {
            "cache_hit": False,
            "query": natural_language_query,
            "semantic_schema": schema_context,
            "date_filter_templates": DEFAULT_CONFIG["date_filter_templates"],
            "llm_instructions": {
                "task": "Generate an Oracle SQL SELECT query to answer the user's question",
                "guidelines": [
                    "Use semantic schema for column descriptions and valid enum values",
                    "Apply date filter templates for time-based queries",
                    "Use proper Oracle SQL syntax (e.g., SYSDATE, TO_DATE, etc.)",
                    "Include only SELECT statements - no DML operations",
                    "Apply appropriate WHERE clauses based on user's filters",
                    "Use JOINs if multiple tables are involved",
                    "Limit results to reasonable amounts (use ROWNUM if needed)"
                ],
                "example_date_filters": DEFAULT_CONFIG["date_filter_templates"]
            },
            "next_steps": [
                "1. Generate SQL query using the semantic schema and guidelines",
                "2. Call execute_query() with the generated SQL",
                "3. Call cache_query_result() to cache the result for future use"
            ]
        }
        
        return json.dumps(context, indent=2)
        
    except Exception as e:
        logger.error(f"Error in run_query_with_context: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def cache_query_result(
    natural_language_query: Annotated[str, "Original user question"],
    sql_query: Annotated[str, "SQL query that was executed"],
    result: Annotated[str, "Query result as JSON string"]
) -> str:
    """
    Cache a query result in the FAQ cache for future similar queries.
    This improves response time for frequently asked questions.
    """
    try:
        success = cache_manager.cache_query_result(
            natural_language_query,
            sql_query,
            result
        )
        
        if success:
            return json.dumps({
                "success": True,
                "message": "Query cached successfully in Redis"
            }, indent=2)
        else:
            return json.dumps({
                "success": False,
                "message": "Failed to cache query (Redis may be unavailable)"
            }, indent=2)
        
    except Exception as e:
        logger.error(f"Error caching query result: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def get_faq_stats() -> str:
    """
    Get statistics about the FAQ cache including:
    - Total cached queries
    - Cache hit rate
    - Most popular queries
    - Cache size and memory usage
    """
    try:
        stats = cache_manager.get_faq_stats()
        return json.dumps(stats, indent=2)
    except Exception as e:
        logger.error(f"Error getting FAQ stats: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def get_cached_queries(
    limit: Annotated[int, "Maximum number of queries to return"] = 20,
    min_hits: Annotated[int, "Minimum hit count filter"] = 0
) -> str:
    """
    Get list of cached queries with their metadata.
    Useful for understanding what queries are being asked frequently.
    """
    try:
        result = cache_manager.get_cached_queries(limit, min_hits)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error getting cached queries: {e}")
        return json.dumps({"error": str(e)})

@mcp.tool()
def clear_faq_cache(
    cache_type: Annotated[str, "Type of cache to clear: 'faq', 'schema', or 'all'"] = "all"
) -> str:
    """
    Clear cached data. Options:
    - 'faq': Clear FAQ query cache only
    - 'schema': Clear semantic schema cache only  
    - 'all': Clear both caches
    """
    try:
        result = cache_manager.clear_cache(cache_type)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        return json.dumps({"error": str(e)})


# Run the server
if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    logger.info("Starting Oracle MCP Server...")
    # logger.info(f"Connecting to: {os.getenv('ORACLE_DSN')}")
    
    # Run the MCP server
    mcp.run()
