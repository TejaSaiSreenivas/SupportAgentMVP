"""
Oracle Database MCP Server
Exposes Oracle database operations as MCP tools for AI agents
"""

import os
import json
import logging
from typing import Annotated, List, Dict, Any
from fastmcp import FastMCP
import oracledb

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP(
    name="oracle-database-server",
    dependencies=["oracledb"]
)

# Database connection pool
connection_pool = None

def get_connection():
    """Get database connection from pool"""
    global connection_pool
    if connection_pool is None:
        connection_pool = oracledb.create_pool(
            user=os.getenv("ORACLE_USER"),
            password=os.getenv("ORACLE_PASSWORD"),
            dsn=os.getenv("ORACLE_DSN"),
            min=2,
            max=10,
            increment=1
        )
    return connection_pool.acquire()

@mcp.tool()
def list_tables(schema: Annotated[str, "Schema name (owner)"] = None) -> str:
    """
    List all tables in the Oracle database.
    If schema is provided, lists tables for that schema only.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        if schema:
            query = """
                SELECT table_name, owner
                FROM all_tables
                WHERE owner = :schema
                ORDER BY table_name
            """
            cursor.execute(query, schema=schema.upper())
        else:
            query = """
                SELECT table_name, owner
                FROM user_tables
                ORDER BY table_name
            """
            cursor.execute(query)
        
        tables = cursor.fetchall()
        cursor.close()
        conn.close()
        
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
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get column information
        if schema:
            query = """
                SELECT column_name, data_type, data_length, nullable, data_default
                FROM all_tab_columns
                WHERE table_name = :table_name AND owner = :schema
                ORDER BY column_id
            """
            cursor.execute(query, table_name=table_name.upper(), schema=schema.upper())
        else:
            query = """
                SELECT column_name, data_type, data_length, nullable, data_default
                FROM user_tab_columns
                WHERE table_name = :table_name
                ORDER BY column_id
            """
            cursor.execute(query, table_name=table_name.upper())
        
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
            cursor.execute(pk_query, table_name=table_name.upper(), schema=schema.upper())
        else:
            pk_query = """
                SELECT cols.column_name
                FROM user_constraints cons
                JOIN user_cons_columns cols ON cons.constraint_name = cols.constraint_name
                WHERE cons.constraint_type = 'P'
                AND cons.table_name = :table_name
            """
            cursor.execute(pk_query, table_name=table_name.upper())
        
        primary_keys = [row[0] for row in cursor.fetchall()]
        
        cursor.close()
        conn.close()
        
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
        
        conn = get_connection()
        cursor = conn.cursor()
        
        # Execute query with row limit
        cursor.execute(f"SELECT * FROM ({sql_query}) WHERE ROWNUM <= :max_rows", 
                      max_rows=max_rows)
        
        # Get column names
        columns = [desc[0] for desc in cursor.description]
        
        # Fetch results
        rows = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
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
        conn = get_connection()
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
                cursor.execute(size_query, table_name=table_name.upper(), 
                             schema=schema.upper())
            else:
                size_query = """
                    SELECT SUM(bytes)/1024/1024 as size_mb
                    FROM user_segments
                    WHERE segment_name = :table_name
                """
                cursor.execute(size_query, table_name=table_name.upper())
            
            size_result = cursor.fetchone()
            size_mb = size_result[0] if size_result and size_result[0] else 0
        except:
            size_mb = "N/A (insufficient privileges)"
        
        cursor.close()
        conn.close()
        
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

# Run the server
if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    logger.info("Starting Oracle MCP Server...")
    # logger.info(f"Connecting to: {os.getenv('ORACLE_DSN')}")
    
    # Run the MCP server
    mcp.run()
