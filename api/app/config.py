import os

ELASTICSEARCH_URL = os.getenv("ELASTICSEARCH_URL", "http://127.0.0.1:9200")
CHUNK_INDEX = os.getenv("CHUNK_INDEX", "rag_agentic_chunks")

# Must match the embedding model. Changing it needs a new index and re-indexing every file.
EMBEDDING_DIMENSIONS = 1536
