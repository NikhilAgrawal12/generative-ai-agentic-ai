import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer

# 1. Sample Knowledge Base
documents = [
    "Protocol XT-99 requires a 48-hour calibration cycle before deployment.",
    (
        "To reset the primary database cluster, run the failover script in"
        " /opt/db."
    ),
    "Patients exhibiting acute tachycardia should be monitored via telemetry.",
    (
        "Error 504 occurs when the upstream gateway times out waiting for a"
        " response."
    ),
    (
        "Standard maintenance windows occur every Sunday at 02:00 UTC for"
        " routine patching."
    ),
]

# 2. Initialize Models
embed_model = SentenceTransformer("all-MiniLM-L6-v2")
reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

# 3. Build Keyword (BM25) & Vector Indexes
tokenized_docs = [doc.lower().split() for doc in documents]
bm25 = BM25Okapi(tokenized_docs)
doc_embeddings = embed_model.encode(documents, normalize_embeddings=True)


def hybrid_search_and_rerank(query: str, top_k: int = 2):
    # A. Keyword Search (BM25)
    bm25_scores = bm25.get_scores(query.lower().split())

    # B. Semantic Vector Search (Cosine Similarity)
    query_embedding = embed_model.encode([query], normalize_embeddings=True)[0]
    vector_scores = np.dot(doc_embeddings, query_embedding)

    # C. Combine Candidates (Reciprocal Rank Fusion / Simple Union of Top Hits)
    bm25_top = np.argsort(bm25_scores)[::-1][:3]
    vec_top = np.argsort(vector_scores)[::-1][:3]
    candidate_indices = list(set(bm25_top).union(set(vec_top)))

    candidates = [documents[i] for i in candidate_indices]

    # D. Rerank Candidates with Cross-Encoder
    pairs = [[query, doc] for doc in candidates]
    rerank_scores = reranker.predict(pairs)

    # Sort candidates by reranker score
    ranked_results = sorted(
        zip(candidates, rerank_scores), key=lambda x: x[1], reverse=True
    )
    return ranked_results[:top_k]


# Test the pipeline
query = "How long is the calibration for XT-99?"
results = hybrid_search_and_rerank(query)

print(f"Query: '{query}'\nTop Reranked Results:")
for doc, score in results:
    print(f"[Score: {score:.4f}] {doc}")
