from haystack_integrations.document_stores.elasticsearch import ElasticsearchDocumentStore

from app.config import CHUNK_INDEX, ELASTICSEARCH_URL, EMBEDDING_DIMENSIONS


def build_store(url: str = ELASTICSEARCH_URL, index: str = CHUNK_INDEX) -> ElasticsearchDocumentStore:
    return ElasticsearchDocumentStore(
        hosts=url,
        index=index,
        custom_mapping={
            "properties": {
                "content": {"type": "text", "analyzer": "icu_analyzer"},
                "embedding": {
                    "type": "dense_vector",
                    "dims": EMBEDDING_DIMENSIONS,
                    "index": True,
                    "similarity": "cosine",
                },
            },
            # Metadata is stored as exact values, so filters such as access groups match reliably.
            "dynamic_templates": [{"strings": {"match_mapping_type": "string", "mapping": {"type": "keyword"}}}],
        },
    )
