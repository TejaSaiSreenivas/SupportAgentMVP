"""
Redis-based cache manager for MCP Server
Handles semantic schema and FAQ query caching
"""

import json
import hashlib
import logging
import time
from typing import Optional, Dict, List, Any
from datetime import datetime
import redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


class CacheManager:
    """Redis-based cache manager with semantic schema and FAQ caching"""
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        schema_ttl: int = 3600,  # 60 minutes
        faq_ttl: int = 3600,  # 60 minutes
        similarity_threshold: float = 0.85
    ):
        """
        Initialize Redis cache manager
        
        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
            password: Redis password (optional)
            schema_ttl: TTL for semantic schema cache (seconds)
            faq_ttl: TTL for FAQ query cache (seconds)
            similarity_threshold: Minimum similarity score for cache hits
        """
        self.schema_ttl = schema_ttl
        self.faq_ttl = faq_ttl
        self.similarity_threshold = similarity_threshold
        
        # Redis key prefixes
        self.SCHEMA_PREFIX = "mcp:schema:"
        self.FAQ_PREFIX = "mcp:faq:"
        self.FAQ_INDEX_KEY = "mcp:faq:index"
        
        try:
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,
                socket_connect_timeout=5
            )
            # Test connection
            self.redis_client.ping()
            logger.info(f"Connected to Redis at {host}:{port}")
        except RedisError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            logger.warning("Cache will be disabled")
            self.redis_client = None
    
    def is_available(self) -> bool:
        """Check if Redis is available"""
        if not self.redis_client:
            return False
        try:
            self.redis_client.ping()
            return True
        except RedisError:
            return False
    
    # =========================================================================
    # SEMANTIC SCHEMA CACHE
    # =========================================================================
    
    def get_semantic_schema(self, tables: List[str]) -> Optional[Dict]:
        """Get cached semantic schema for tables"""
        if not self.is_available():
            return None
        
        try:
            cache_key = self._generate_schema_key(tables)
            cached_data = self.redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"Semantic schema cache HIT for tables: {tables}")
                return json.loads(cached_data)
            
            logger.info(f"Semantic schema cache MISS for tables: {tables}")
            return None
        except RedisError as e:
            logger.error(f"Error getting semantic schema from cache: {e}")
            return None
    
    def set_semantic_schema(self, tables: List[str], schema: Dict) -> bool:
        """Cache semantic schema for tables"""
        if not self.is_available():
            return False
        
        try:
            cache_key = self._generate_schema_key(tables)
            self.redis_client.setex(
                cache_key,
                self.schema_ttl,
                json.dumps(schema)
            )
            logger.info(f"Cached semantic schema for tables: {tables}")
            return True
        except RedisError as e:
            logger.error(f"Error caching semantic schema: {e}")
            return False
    
    def _generate_schema_key(self, tables: List[str]) -> str:
        """Generate cache key for schema"""
        tables_str = ",".join(sorted(tables))
        return f"{self.SCHEMA_PREFIX}{tables_str}"
    
    # =========================================================================
    # FAQ QUERY CACHE
    # =========================================================================
    
    def find_similar_query(self, query: str) -> Optional[Dict]:
        """Find similar cached query using similarity matching"""
        if not self.is_available():
            return None
        
        try:
            normalized_query = self._normalize_query(query)
            
            # Get all FAQ query keys from index
            faq_keys = self.redis_client.smembers(self.FAQ_INDEX_KEY)
            
            for cache_key in faq_keys:
                cached_data = self.redis_client.get(cache_key)
                if not cached_data:
                    # Expired entry, remove from index
                    self.redis_client.srem(self.FAQ_INDEX_KEY, cache_key)
                    continue
                
                cached_entry = json.loads(cached_data)
                cached_query = cached_entry.get("normalized_query", "")
                
                score = self._similarity_score(normalized_query, cached_query)
                
                if score >= self.similarity_threshold:
                    # Update hit count
                    cached_entry["hit_count"] = cached_entry.get("hit_count", 0) + 1
                    self.redis_client.setex(cache_key, self.faq_ttl, json.dumps(cached_entry))
                    
                    logger.info(f"FAQ cache HIT! Similarity: {score:.2f} for query: '{query}'")
                    return {
                        "cache_key": cache_key,
                        "score": score,
                        "entry": cached_entry
                    }
            
            logger.info(f"FAQ cache MISS for query: '{query}'")
            return None
        except RedisError as e:
            logger.error(f"Error finding similar query: {e}")
            return None
    
    def cache_query_result(
        self,
        natural_language_query: str,
        sql_query: str,
        result: Any
    ) -> bool:
        """Cache a query result"""
        if not self.is_available():
            return False
        
        try:
            normalized_query = self._normalize_query(natural_language_query)
            cache_key = self._generate_query_key(normalized_query)
            
            cache_entry = {
                "original_query": natural_language_query,
                "normalized_query": normalized_query,
                "sql": sql_query,
                "result": result if isinstance(result, dict) else json.loads(result),
                "timestamp": time.time(),
                "hit_count": 1
            }
            
            # Store in Redis with TTL
            self.redis_client.setex(
                cache_key,
                self.faq_ttl,
                json.dumps(cache_entry)
            )
            
            # Add to index
            self.redis_client.sadd(self.FAQ_INDEX_KEY, cache_key)
            
            logger.info(f"Cached query: '{natural_language_query}'")
            return True
        except (RedisError, json.JSONDecodeError) as e:
            logger.error(f"Error caching query result: {e}")
            return False
    
    def _generate_query_key(self, normalized_query: str) -> str:
        """Generate cache key for FAQ query"""
        query_hash = hashlib.sha256(normalized_query.encode()).hexdigest()[:16]
        return f"{self.FAQ_PREFIX}{query_hash}"
    
    def _normalize_query(self, query: str) -> str:
        """Normalize query for consistent caching"""
        return " ".join(query.lower().split())
    
    def _similarity_score(self, query1: str, query2: str) -> float:
        """Calculate word-based similarity score"""
        words1 = set(query1.split())
        words2 = set(query2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    # =========================================================================
    # CACHE STATISTICS
    # =========================================================================
    
    def get_faq_stats(self) -> Dict:
        """Get FAQ cache statistics"""
        if not self.is_available():
            return {
                "error": "Redis not available",
                "total_cached_queries": 0
            }
        
        try:
            # Get all FAQ keys
            faq_keys = list(self.redis_client.smembers(self.FAQ_INDEX_KEY))
            
            queries = []
            for cache_key in faq_keys:
                cached_data = self.redis_client.get(cache_key)
                if cached_data:
                    entry = json.loads(cached_data)
                    queries.append({
                        "query": entry.get("original_query", ""),
                        "hit_count": entry.get("hit_count", 0),
                        "age_seconds": int(time.time() - entry.get("timestamp", 0)),
                        "cached_at": datetime.fromtimestamp(entry.get("timestamp", 0)).isoformat()
                    })
            
            # Sort by hit count
            queries.sort(key=lambda x: x["hit_count"], reverse=True)
            
            # Get schema cache count
            schema_count = len(list(self.redis_client.scan_iter(match=f"{self.SCHEMA_PREFIX}*")))
            
            return {
                "total_cached_queries": len(queries),
                "cache_ttl_seconds": self.faq_ttl,
                "top_queries": queries[:10],
                "semantic_schema_cache_entries": schema_count
            }
        except RedisError as e:
            logger.error(f"Error getting FAQ stats: {e}")
            return {"error": str(e)}
    
    def get_cached_queries(self, limit: int = 20, min_hits: int = 0) -> Dict:
        """Get list of cached queries"""
        if not self.is_available():
            return {"queries": [], "total_active_queries": 0}
        
        try:
            faq_keys = list(self.redis_client.smembers(self.FAQ_INDEX_KEY))
            
            queries = []
            for cache_key in faq_keys:
                cached_data = self.redis_client.get(cache_key)
                if cached_data:
                    entry = json.loads(cached_data)
                    hit_count = entry.get("hit_count", 0)
                    
                    if hit_count >= min_hits:
                        queries.append({
                            "query": entry.get("original_query", ""),
                            "sql": entry.get("sql", ""),
                            "hit_count": hit_count,
                            "age_seconds": int(time.time() - entry.get("timestamp", 0)),
                            "cached_at": datetime.fromtimestamp(entry.get("timestamp", 0)).isoformat()
                        })
            
            # Sort by hit count
            queries.sort(key=lambda x: x["hit_count"], reverse=True)
            
            return {
                "total_active_queries": len(queries),
                "filtered_count": len(queries),
                "queries": queries[:limit]
            }
        except RedisError as e:
            logger.error(f"Error getting cached queries: {e}")
            return {"error": str(e)}
    
    # =========================================================================
    # CACHE MANAGEMENT
    # =========================================================================
    
    def clear_cache(self, cache_type: str = "all") -> Dict:
        """Clear cached data"""
        if not self.is_available():
            return {"error": "Redis not available"}
        
        try:
            cleared = []
            
            if cache_type in ["faq", "all"]:
                # Get all FAQ keys and delete them
                faq_keys = list(self.redis_client.smembers(self.FAQ_INDEX_KEY))
                if faq_keys:
                    self.redis_client.delete(*faq_keys)
                self.redis_client.delete(self.FAQ_INDEX_KEY)
                cleared.append(f"FAQ cache ({len(faq_keys)} entries)")
            
            if cache_type in ["schema", "all"]:
                # Delete all schema keys
                schema_keys = list(self.redis_client.scan_iter(match=f"{self.SCHEMA_PREFIX}*"))
                if schema_keys:
                    self.redis_client.delete(*schema_keys)
                cleared.append(f"Semantic schema cache ({len(schema_keys)} entries)")
            
            logger.info(f"Cleared: {', '.join(cleared)}")
            
            return {
                "success": True,
                "cleared": cleared,
                "message": f"Successfully cleared {cache_type} cache"
            }
        except RedisError as e:
            logger.error(f"Error clearing cache: {e}")
            return {"error": str(e)}
    
    def close(self):
        """Close Redis connection"""
        if self.redis_client:
            try:
                self.redis_client.close()
                logger.info("Redis connection closed")
            except RedisError as e:
                logger.error(f"Error closing Redis connection: {e}")
