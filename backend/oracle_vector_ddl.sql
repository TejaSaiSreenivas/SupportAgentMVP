-- =============================================================================
-- Oracle AI Vector Search — DDL for RAG Document Chunks
-- =============================================================================
-- Requires: Oracle Database 23ai (23c Free / Oracle Database 23ai Cloud)
-- The VECTOR data type and VECTOR_DISTANCE() function are 23ai features.
-- Run this script once against the application schema before starting the app.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. Document Chunks Table
--    Stores chunked text alongside its vector embedding for similarity search.
-- -----------------------------------------------------------------------------

CREATE TABLE RAG_DOCUMENT_CHUNKS (
    -- Surrogate primary key (auto-increment, no sequence needed)
    ID              NUMBER          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    -- Foreign key to your DOCUMENTS metadata table
    DOCUMENT_ID     NUMBER          NOT NULL,

    -- Multi-tenant isolation key — every search is scoped to a project
    PROJECT_ID      NUMBER          NOT NULL,

    -- Optional organisation grouping (nullable for backward compatibility)
    ORGANIZATION_ID NUMBER,

    -- Human-readable source reference
    FILENAME        VARCHAR2(500)   NOT NULL,

    -- Zero-based position of this chunk within the parent document
    CHUNK_INDEX     NUMBER          NOT NULL,

    -- The actual text content of this chunk
    CHUNK_TEXT      CLOB            NOT NULL,

    -- 768-dimension FLOAT32 vector produced by the embedding model.
    -- Change the dimension to match your EMBEDDING_MODEL output:
    --   text-embedding-004  → 768
    --   text-embedding-005  → 768  (768 default, 256/512/1024 configurable)
    --   textembedding-gecko → 768
    EMBEDDING       VECTOR(768, FLOAT32),

    -- Audit timestamp
    CREATED_AT      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE  RAG_DOCUMENT_CHUNKS               IS 'Chunked document text with vector embeddings for RAG semantic search.';
COMMENT ON COLUMN RAG_DOCUMENT_CHUNKS.DOCUMENT_ID   IS 'FK to the documents metadata table.';
COMMENT ON COLUMN RAG_DOCUMENT_CHUNKS.PROJECT_ID    IS 'Scopes search results to a single project (multi-tenant isolation).';
COMMENT ON COLUMN RAG_DOCUMENT_CHUNKS.EMBEDDING     IS '768-dim FLOAT32 vector from the embedding model.';


-- -----------------------------------------------------------------------------
-- 2. B-Tree Indexes for filtered queries
-- -----------------------------------------------------------------------------

-- Used in WHERE PROJECT_ID = :project_id (every search query)
CREATE INDEX IDX_RAG_PROJECT_ID
    ON RAG_DOCUMENT_CHUNKS (PROJECT_ID);

-- Used for document-level deletes / re-ingestion
CREATE INDEX IDX_RAG_DOCUMENT_ID
    ON RAG_DOCUMENT_CHUNKS (DOCUMENT_ID);

-- Composite index useful when deleting by both keys
CREATE INDEX IDX_RAG_DOC_PROJ
    ON RAG_DOCUMENT_CHUNKS (DOCUMENT_ID, PROJECT_ID);


-- -----------------------------------------------------------------------------
-- 3. Vector Index for Approximate Nearest Neighbour (ANN) search
--    INMEMORY NEIGHBOR GRAPH (IVF) is the recommended index type for
--    COSINE distance in Oracle 23ai.
-- -----------------------------------------------------------------------------

CREATE VECTOR INDEX IDX_RAG_EMBEDDING
    ON RAG_DOCUMENT_CHUNKS (EMBEDDING)
    ORGANIZATION INMEMORY NEIGHBOR GRAPH
    DISTANCE COSINE
    WITH TARGET ACCURACY 95;

-- Note: The vector index is advisory for ANN search.  Exact (brute-force)
-- search is used automatically when the table is small or the index has not
-- yet been built.  Oracle chooses the plan based on cost.


-- =============================================================================
-- Verification queries (run after creation)
-- =============================================================================

-- Confirm table exists
SELECT table_name, num_rows
FROM   user_tables
WHERE  table_name = 'RAG_DOCUMENT_CHUNKS';

-- Confirm indexes
SELECT index_name, index_type, status
FROM   user_indexes
WHERE  table_name = 'RAG_DOCUMENT_CHUNKS';

-- Confirm vector index
SELECT index_name, index_type
FROM   user_indexes
WHERE  table_name  = 'RAG_DOCUMENT_CHUNKS'
  AND  index_name  = 'IDX_RAG_EMBEDDING';
