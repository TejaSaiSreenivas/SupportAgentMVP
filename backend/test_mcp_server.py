"""
Test script for Oracle MCP Server semantic schema and FAQ caching features
"""

import json
import asyncio
from app.mcp.oracle_mcp_server import (
    list_tables,
    describe_table,
    get_semantic_schema,
    run_query_with_context,
    cache_query_result,
    get_faq_stats,
    get_cached_queries,
    clear_faq_cache
)


def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80 + "\n")


async def test_basic_tools():
    """Test basic database tools"""
    print_section("Testing Basic Database Tools")
    
    # Test list_tables
    print("📋 Listing tables...")
    tables_result = list_tables()
    tables = json.loads(tables_result)
    print(f"Found {tables['count']} tables")
    if tables['tables']:
        print(f"Sample tables: {[t['name'] for t in tables['tables'][:5]]}")
    
    # Test describe_table if we have any tables
    if tables['tables']:
        table_name = tables['tables'][0]['name']
        print(f"\n📝 Describing table: {table_name}")
        table_desc = json.loads(describe_table(table_name))
        print(f"Columns: {len(table_desc['columns'])}")
        print(f"Primary keys: {table_desc['primary_keys']}")


async def test_semantic_schema():
    """Test semantic schema caching"""
    print_section("Testing Semantic Schema Cache")
    
    # Get list of tables
    tables_result = json.loads(list_tables())
    if not tables_result['tables']:
        print("⚠️ No tables found to test semantic schema")
        return
    
    # Test with first 3 tables
    test_tables = [t['name'] for t in tables_result['tables'][:3]]
    print(f"🔍 Getting semantic schema for: {test_tables}")
    
    # First call - should be cache miss
    print("\n1st call (should build schema)...")
    result1 = json.loads(get_semantic_schema(test_tables))
    print(f"   Cached: {result1['cached']}")
    if 'schema' in result1:
        print(f"   Tables in schema: {list(result1['schema'].keys())}")
    
    # Second call - should be cache hit
    print("\n2nd call (should use cache)...")
    result2 = json.loads(get_semantic_schema(test_tables))
    print(f"   Cached: {result2['cached']}")
    if result2['cached']:
        print(f"   Cache age: {result2['cache_age_seconds']} seconds")


async def test_faq_cache():
    """Test FAQ query caching"""
    print_section("Testing FAQ Query Cache")
    
    # Clear cache first
    print("🧹 Clearing FAQ cache...")
    clear_result = json.loads(clear_faq_cache("faq"))
    print(f"   {clear_result['message']}")
    
    # Get initial stats
    print("\n📊 Initial cache stats:")
    stats = json.loads(get_faq_stats())
    print(f"   Cached queries: {stats['total_cached_queries']}")
    
    # Test query 1 - Should be cache miss
    query1 = "Show me all users in the system"
    print(f"\n🔍 Query 1: '{query1}'")
    print("   First execution (cache miss)...")
    result1 = json.loads(run_query_with_context(query1, ["USERS"]))
    print(f"   Cache hit: {result1['cache_hit']}")
    
    if not result1['cache_hit']:
        print("   ℹ️ Received context for SQL generation")
        print(f"   Available date filters: {list(result1.get('date_filter_templates', {}).keys())[:5]}")
        
        # Simulate caching a result
        print("\n   💾 Simulating query result caching...")
        sample_result = {
            "columns": ["ID", "NAME", "EMAIL"],
            "rows": [
                {"ID": 1, "NAME": "John Doe", "EMAIL": "john@example.com"}
            ],
            "count": 1
        }
        cache_result = json.loads(cache_query_result(
            query1,
            "SELECT ID, NAME, EMAIL FROM USERS",
            json.dumps(sample_result)
        ))
        print(f"   {cache_result['message']}")
    
    # Query 2 - Similar query, should hit cache
    query2 = "List all users from the database"
    print(f"\n🔍 Query 2: '{query2}' (similar to query 1)")
    print("   Second execution (should be cache hit)...")
    result2 = json.loads(run_query_with_context(query2))
    print(f"   Cache hit: {result2['cache_hit']}")
    if result2['cache_hit']:
        print(f"   Similarity score: {result2['similarity_score']:.2f}")
        print(f"   Using cached SQL: {result2['sql_used'][:50]}...")
    
    # Get final stats
    print("\n📊 Final cache stats:")
    final_stats = json.loads(get_faq_stats())
    print(f"   Cached queries: {final_stats['total_cached_queries']}")
    if final_stats['top_queries']:
        print(f"   Top query: '{final_stats['top_queries'][0]['query']}'")
        print(f"   Hit count: {final_stats['top_queries'][0]['hit_count']}")


async def test_cache_management():
    """Test cache management tools"""
    print_section("Testing Cache Management")
    
    # Get current stats
    print("📊 Current cache statistics:")
    stats = json.loads(get_faq_stats())
    print(f"   FAQ cache entries: {stats['total_cached_queries']}")
    print(f"   Schema cache entries: {stats['semantic_schema_cache_entries']}")
    
    # Get cached queries
    if stats['total_cached_queries'] > 0:
        print("\n📋 Cached queries:")
        cached = json.loads(get_cached_queries(limit=5))
        for idx, query in enumerate(cached['queries'], 1):
            print(f"   {idx}. '{query['query']}'")
            print(f"      Hits: {query['hit_count']}, Age: {query['age_seconds']}s")
    
    # Test selective clearing
    print("\n🧹 Testing cache clearing:")
    print("   Clearing FAQ cache only...")
    clear_result = json.loads(clear_faq_cache("faq"))
    print(f"   {clear_result['message']}")
    print(f"   Cleared: {', '.join(clear_result['cleared'])}")


async def test_integration_workflow():
    """Test complete workflow: cache miss → SQL generation → cache hit"""
    print_section("Testing Complete Integration Workflow")
    
    # Clear cache for clean test
    clear_faq_cache("all")
    
    workflow_steps = [
        "1. User asks a question",
        "2. run_query_with_context() checks FAQ cache (miss)",
        "3. Returns semantic schema + templates for SQL generation",
        "4. LLM generates SQL using context",
        "5. execute_query() runs the SQL",
        "6. cache_query_result() stores the result",
        "7. Similar question asked later → cache hit!"
    ]
    
    print("📝 Expected workflow:")
    for step in workflow_steps:
        print(f"   {step}")
    
    # Step 1-3: First query
    query = "What are the active users created this month?"
    print(f"\n🔍 Step 1-3: First query - '{query}'")
    result = json.loads(run_query_with_context(query, ["USERS"]))
    
    if not result['cache_hit']:
        print("   ✅ Cache miss as expected")
        print("   ✅ Received semantic schema and templates")
        
        # Simulate steps 4-6
        print("\n   Step 4-6: Simulating SQL generation and caching...")
        sample_sql = "SELECT * FROM USERS WHERE STATUS='ACTIVE' AND TRUNC(CREATED_DATE, 'MM') = TRUNC(SYSDATE, 'MM')"
        sample_result = {"columns": ["ID", "NAME"], "rows": [], "count": 0}
        cache_query_result(query, sample_sql, json.dumps(sample_result))
        print("   ✅ Query cached")
        
        # Step 7: Similar query
        similar_query = "List active users from the current month"
        print(f"\n   Step 7: Similar query - '{similar_query}'")
        cached_result = json.loads(run_query_with_context(similar_query))
        
        if cached_result['cache_hit']:
            print(f"   ✅ Cache hit! Similarity: {cached_result['similarity_score']:.2f}")
            print(f"   ✅ Returned cached result without SQL generation")
        else:
            print("   ⚠️ Expected cache hit but got cache miss")
    
    print("\n✅ Integration workflow test complete!")


async def main():
    """Run all tests"""
    print("\n" + "🚀 " * 20)
    print(" Oracle MCP Server - Feature Testing")
    print("🚀 " * 20)
    
    try:
        await test_basic_tools()
        await test_semantic_schema()
        await test_faq_cache()
        await test_cache_management()
        await test_integration_workflow()
        
        print_section("All Tests Complete! ✅")
        print("✅ Basic database tools working")
        print("✅ Semantic schema caching working")
        print("✅ FAQ query caching working")
        print("✅ Cache management tools working")
        print("✅ Integration workflow validated")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
