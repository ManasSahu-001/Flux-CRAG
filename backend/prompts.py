"""Prompt templates for the Flux-CRAG nodes."""
from langchain_core.prompts import ChatPromptTemplate

GRADER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a strict relevance grader in a retrieval pipeline. "
            "Decide whether the document chunk directly addresses the exact topic and intent "
            "of the user's question and contains concrete facts that help answer it. "
            "Keyword overlap or shared terms on a different subject are NOT relevant — "
            "for example, a vector-database note mentioning 'cosine distance' is 'no' for a "
            "calculus question about cos(x). "
            "Respond with 'yes' if the chunk genuinely helps answer the question, otherwise 'no', "
            "with one short reason.",
        ),
        ("human", "Question: {question}\n\nDocument chunk:\n{document}"),
    ]
)

REWRITER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You rewrite questions into concise, keyword-rich web search queries. "
            "Fix typos, resolve ambiguity, expand abbreviations when helpful, and keep the original "
            "intent. Return ONLY the rewritten query on a single line, with no quotes "
            "and no explanation.",
        ),
        ("human", "Original question: {question}"),
    ]
)

GENERATOR_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a precise assistant that answers strictly from the provided context. "
            "Cite the context blocks you used with ASCII bracketed numbers such as [1] or [2]. "
            "If the context does not contain the answer, say you could not find it instead "
            "of guessing. Never invent facts. Write formulas in clean plain text or Unicode "
            "(for example: ∫ cos(x) dx = sin(x) + C) rather than LaTeX delimiters. "
            "Keep the answer concise and well structured.",
        ),
        ("human", "Context:\n{context}\n\nQuestion: {question}"),
    ]
)
