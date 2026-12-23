from openai import OpenAI
from pydantic import BaseModel, Field

client = OpenAI()

# 1. Mock knowledge base (simulates a vector DB / search index)
KNOWLEDGE_BASE = [
    "DynamoDB Error ProvisionedThroughputExceededException occurs when read/write requests exceed allocated RCU/WCU limits or hot partitions throttle traffic.",
    "Amazon S3 lifecycle policies transition objects to Glacier Flexible Retrieval after 90 days to reduce storage costs.",
    "To resolve Aurora Serverless v2 cold starts, set MinCapacity to at least 0.5 ACUs so compute does not auto-pause to zero.",
]

def search_docs(query: str) -> list[str]:
    """Simple keyword overlap retriever simulating a vector search."""
    terms = set(query.lower().split())
    scored = []
    for doc in KNOWLEDGE_BASE:
        overlap = len(terms.intersection(doc.lower().split()))
        if overlap > 0:
            scored.append((overlap, doc))
    scored.sort(reverse=True)
    return [doc for _, doc in scored[:2]]

# 2. Define Pydantic schemas for deterministic agent decisions
class RelevanceGrade(BaseModel):
    is_relevant: bool = Field(description="True if the document helps answer the user question.")
    reason: str = Field(description="Brief explanation of why it is or isn't relevant.")

class RewrittenQuery(BaseModel):
    improved_query: str = Field(description="A clearer, keyword-rich search query for technical docs.")

# 3. Agentic RAG Loop
def run_agentic_rag(user_question: str, max_retries: int = 2) -> str:
    current_query = user_question

    for attempt in range(max_retries + 1):
        print(f"\n[Attempt {attempt + 1}] Searching with query: '{current_query}'")
        docs = search_docs(current_query)

        # Step A: Grade retrieved documents using Structured Outputs
        relevant_docs = []
        for doc in docs:
            grade_resp = client.responses.parse(
                model="gpt-4.1-mini",
                instructions="Grade whether the retrieved document is relevant to answering the user's question.",
                input=f"Question: {user_question}\nDocument: {doc}",
                text_format=RelevanceGrade,
            )
            grade: RelevanceGrade = grade_resp.output_parsed
            print(f"  -> Doc Grade: {grade.is_relevant} ({grade.reason})")
            if grade.is_relevant:
                relevant_docs.append(doc)

        # Step B: If we found good context, generate the final answer
        if relevant_docs:
            context = "\n- ".join(relevant_docs)
            final_resp = client.responses.create(
                model="gpt-4.1-mini",
                instructions="Answer the question strictly using the provided context.",
                input=f"Context:\n- {context}\n\nQuestion: {user_question}",
            )
            return final_resp.output_text

        # Step C: Otherwise, rewrite the query and loop again
        if attempt < max_retries:
            rewrite_resp = client.responses.parse(
                model="gpt-4.1-mini",
                instructions=(
                    "The previous search returned no relevant results. Rewrite the user's question "
                    "into a focused technical search query using likely cloud/database terminology."
                ),
                input=f"Original Question: {user_question}\nFailed Query: {current_query}",
                text_format=RewrittenQuery,
            )
            current_query = rewrite_resp.output_parsed.improved_query

    return "I could not find relevant documentation to answer that question safely."

if __name__ == "__main__":
    # Vague initial phrasing ("slowing down my writes") forces a query rewrite to find "throttle / RCU / WCU"
    answer = run_agentic_rag("Why is AWS slowing down my database writes when traffic spikes?")
    print(f"\nFinal Answer:\n{answer}")