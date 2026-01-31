# Oracle MCP Server - Semantic Schema & FAQ Caching

## Overview

The Oracle MCP Server provides intelligent database operations with semantic understanding and FAQ caching. It exposes Oracle database operations as MCP tools for AI agents with advanced features for SQL generation accuracy and performance.

## Key Features

### 1. **Semantic Schema Cache**
- Enriches database schema with business context
- Auto-discovers valid enum values from data
- Provides date filter templates
- Caches schema for 60 minutes
- Includes column descriptions and relationships

### 2. **FAQ Query Cache**
- Caches frequently asked questions with results
- Similarity-based matching for near-duplicate queries
- 60-minute TTL for cached results
- Tracks hit counts and cache statistics
- Improves response time for common queries

### 3. **Intelligent SQL Generation**
- Provides LLM with rich context for accurate SQL
- Date filter templates for Oracle-specific syntax
- Column descriptions and valid enum values
- SQL generation guidelines
- Common join patterns

### 4. **Configuration-Driven**
- Optional `mcp_config.json` for customization
- Date filter templates
- Default filters for tables
- Column descriptions
- Cache settings

## MCP Tools

### Core Database Tools

#### `list_tables(schema: str = None)`
Lists all tables in the Oracle database.

```python
# Example
list_tables()  # Lists all user tables
list_tables(schema="MYSCHEMA")  # Lists tables in specific schema
```

#### `describe_table(table_name: str, schema: str = None)`
Get detailed table information including columns, types, and constraints.

```python
# Example
describe_table("USERS")
describe_table("INVOICES", schema="FINANCE")
```

#### `execute_query(sql_query: str, max_rows: int = 100)`
Execute read-only SELECT queries safely.

```python
# Example
execute_query("SELECT * FROM USERS WHERE STATUS = 'ACTIVE'")
execute_query("SELECT COUNT(*) FROM ORDERS", max_rows=1)
```

#### `get_table_stats(table_name: str, schema: str = None)`
Get statistics about a table including row count and size.

```python
# Example
get_table_stats("USERS")
```

### Semantic Schema Tools

#### `get_semantic_schema(tables: List[str])`
Get enriched semantic schema for tables with business context.

**Returns:**
- Column descriptions
- Valid enum values discovered from data
- Date filter templates
- Primary keys and relationships
- Cache metadata

**Example:**
```python
get_semantic_schema(["USERS", "ORDERS", "INVOICES"])
```

**Response Structure:**
```json
{
  "cached": false,
  "schema": {
    "USERS": {
      "columns": {
        "STATUS": {
          "type": "VARCHAR2(20)",
          "description": "Workflow state of the record",
          "valid_values": ["ACTIVE", "INACTIVE", "SUSPENDED"],
          "nullable": false
        },
        "CREATED_DATE": {
          "type": "DATE",
          "description": "Record creation datetime",
          "date_filters": {
            "today": "TRUNC(CREATED_DATE) = TRUNC(SYSDATE)",
            "last_7_days": "CREATED_DATE >= SYSDATE - 7"
          }
        }
      },
      "default_filter": "STATUS != 'DELETED'"
    }
  },
  "cache_age_seconds": 0
}
```

### FAQ Cache Tools

#### `run_query_with_context(natural_language_query: str, tables: List[str] = None)`
Intelligent query execution with FAQ caching and semantic context.

**Workflow:**
1. Checks FAQ cache for similar queries
2. If cached, returns result immediately
3. If not cached, provides semantic schema + LLM templates
4. LLM generates SQL using context
5. Execute SQL and cache result

**Example - Cache Hit:**
```python
run_query_with_context("Show me active users created today")
```

**Response (Cache Hit):**
```json
{
  "cache_hit": true,
  "similarity_score": 0.92,
  "original_query": "List active users created today",
  "sql_used": "SELECT * FROM USERS WHERE STATUS='ACTIVE' AND TRUNC(CREATED_DATE)=TRUNC(SYSDATE)",
  "result": {...},
  "cached_at": "2024-01-15T10:30:00",
  "cache_age_seconds": 120
}
```

**Example - Cache Miss:**
```python
run_query_with_context("What are the top 10 customers by order value?", ["CUSTOMERS", "ORDERS"])
```

**Response (Cache Miss):**
```json
{
  "cache_hit": false,
  "query": "What are the top 10 customers by order value?",
  "semantic_schema": {...},
  "date_filter_templates": {...},
  "llm_instructions": {
    "task": "Generate an Oracle SQL SELECT query",
    "guidelines": [
      "Use semantic schema for column descriptions",
      "Apply date filter templates",
      "Use proper Oracle SQL syntax"
    ]
  },
  "next_steps": [
    "1. Generate SQL query",
    "2. Call execute_query()",
    "3. Call cache_query_result()"
  ]
}
```

#### `cache_query_result(natural_language_query: str, sql_query: str, result: str)`
Cache a query result in the FAQ cache.

**Example:**
```python
cache_query_result(
  "Show active users",
  "SELECT * FROM USERS WHERE STATUS='ACTIVE'",
  '{"columns": [...], "rows": [...]}'
)
```

#### `get_faq_stats()`
Get FAQ cache statistics.

**Returns:**
```json
{
  "total_cached_queries": 42,
  "expired_entries": 5,
  "cache_ttl_seconds": 3600,
  "top_queries": [
    {
      "query": "Show active users created today",
      "hit_count": 15,
      "age_seconds": 450,
      "cached_at": "2024-01-15T10:00:00"
    }
  ],
  "semantic_schema_cache_entries": 3
}
```

#### `get_cached_queries(limit: int = 20, min_hits: int = 0)`
Get list of cached queries with metadata.

**Example:**
```python
get_cached_queries(limit=10, min_hits=2)  # Get top 10 queries with at least 2 hits
```

#### `clear_faq_cache(cache_type: str = "all")`
Clear cached data.

**Options:**
- `"faq"`: Clear FAQ query cache only
- `"schema"`: Clear semantic schema cache only
- `"all"`: Clear both caches

**Example:**
```python
clear_faq_cache("faq")  # Clear FAQ cache
clear_faq_cache("all")  # Clear everything
```

## Configuration

### mcp_config.json

Create `app/mcp/mcp_config.json` to customize behavior:

```json
{
  "date_filter_templates": {
    "today": "TRUNC(column_name) = TRUNC(SYSDATE)",
    "yesterday": "TRUNC(column_name) = TRUNC(SYSDATE) - 1",
    "this_week": "TRUNC(column_name) >= TRUNC(SYSDATE, 'IW')",
    "last_7_days": "column_name >= TRUNC(SYSDATE) - 7",
    "last_30_days": "column_name >= TRUNC(SYSDATE) - 30"
  },
  "default_filters": {
    "USERS": "STATUS != 'DELETED'",
    "ORDERS": "IS_ACTIVE = 1"
  },
  "column_descriptions": {
    "STATUS": "Workflow state of the record",
    "CREATED_DATE": "Record creation timestamp",
    "ORG_ID": "Organization identifier"
  },
  "cache_settings": {
    "semantic_schema_ttl_seconds": 3600,
    "faq_cache_ttl_seconds": 3600,
    "similarity_threshold": 0.85,
    "max_enum_values": 50
  },
  "sql_generation_guidelines": [
    "Always use TRUNC() for date comparisons",
    "Use SYSDATE for current date/time",
    "Use NVL() for NULL handling",
    "Limit results with ROWNUM"
  ]
}
```

### Cache Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `semantic_schema_ttl_seconds` | 3600 | Semantic schema cache lifetime |
| `faq_cache_ttl_seconds` | 3600 | FAQ query cache lifetime |
| `similarity_threshold` | 0.85 | Minimum similarity score for cache hits |
| `max_enum_values` | 50 | Maximum distinct values to discover |

## Usage in Support Agent

The support agent uses these tools through the `OracleMCPTool`:

```python
# support_agent.py
class OracleMCPTool(BaseTool):
    name: str = "oracle_database"
    description: str = """Query Oracle database for real-time operational data.
    
    Use 'run_query_with_context' for intelligent query execution with FAQ caching.
    Provides semantic schema and SQL generation templates for accurate queries.
    """
    
    def _run(self, natural_language_query: str) -> str:
        # Use the intelligent query tool
        result = run_query_with_context(
            natural_language_query=natural_language_query,
            tables=["USERS", "ORGANIZATIONS", "PROJECTS"]
        )
        
        # If cache miss, result contains context for SQL generation
        # If cache hit, result contains cached query results
        return result
```

## Workflow Example

### New Query (Cache Miss)

1. User asks: "Show me all active users created in the last 7 days"
2. Agent calls `run_query_with_context("Show me all active users created in the last 7 days", ["USERS"])`
3. MCP checks FAQ cache → No match found
4. MCP returns semantic schema with:
   - Column descriptions (STATUS = "Workflow state")
   - Valid values (STATUS: ["ACTIVE", "INACTIVE", "SUSPENDED"])
   - Date filter templates (last_7_days: "CREATED_DATE >= SYSDATE - 7")
5. Agent LLM generates SQL:
   ```sql
   SELECT * FROM USERS 
   WHERE STATUS = 'ACTIVE' 
   AND CREATED_DATE >= SYSDATE - 7
   ```
6. Agent calls `execute_query(sql)`
7. Agent calls `cache_query_result(query, sql, result)` to cache for future

### Repeat Query (Cache Hit)

1. User asks: "List active users from the past week"
2. Agent calls `run_query_with_context("List active users from the past week")`
3. MCP checks FAQ cache → Similarity 0.91 with cached query
4. MCP returns cached result immediately
5. Agent responds with cached data (no SQL generation needed)

## Benefits

1. **Faster Responses**: FAQ cache eliminates repeated SQL generation and execution
2. **Better Accuracy**: Semantic schema provides LLM with valid values and templates
3. **Reduced Load**: Caching reduces database queries and LLM API calls
4. **Oracle-Specific**: Date templates and syntax guidelines ensure Oracle compatibility
5. **Intelligent Matching**: Similarity-based caching catches rephrased questions
6. **Observable**: Cache statistics and management tools for monitoring

## Cache Management

Monitor cache performance:

```python
# Get statistics
get_faq_stats()

# View popular queries
get_cached_queries(limit=20, min_hits=5)

# Clear old caches
clear_faq_cache("faq")
```

## Best Practices

1. **Specify Tables**: Always pass relevant tables to `run_query_with_context()`
2. **Cache Results**: Call `cache_query_result()` after successful queries
3. **Monitor Stats**: Regularly check `get_faq_stats()` for cache effectiveness
4. **Configure Filters**: Add default filters in config for common table filters
5. **Enrich Descriptions**: Add column descriptions for business context
6. **Use Templates**: Leverage date filter templates for time-based queries

## Troubleshooting

### Cache Not Working

Check cache settings:
```python
get_faq_stats()  # Verify cache has entries
```

### Low Cache Hit Rate

Adjust similarity threshold in `mcp_config.json`:
```json
{
  "cache_settings": {
    "similarity_threshold": 0.75
  }
}
```

### Enum Discovery Slow

Reduce max values in config:
```json
{
  "cache_settings": {
    "max_enum_values": 20
  }
}
```

## Architecture

```
User Query → Support Agent
    ↓
run_query_with_context()
    ↓
FAQ Cache Check
    ├─ Cache Hit → Return cached result
    └─ Cache Miss → Return semantic schema + templates
         ↓
    LLM generates SQL using context
         ↓
    execute_query(sql)
         ↓
    cache_query_result(query, sql, result)
```

## Future Enhancements

- [ ] Vector embeddings for better similarity matching
- [ ] Query plan analysis for optimization suggestions
- [ ] Automatic index recommendations
- [ ] Query performance metrics
- [ ] Multi-table join suggestions
- [ ] Persistent cache storage (Redis/SQLite)
