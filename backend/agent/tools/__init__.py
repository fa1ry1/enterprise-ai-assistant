"""Agent tools: weather, time, calculator, and RAG search.

Each tool is a plain Python function with:
- A JSON schema definition (for LLM tool calling)
- An execute() method that returns a result dict

The RAG search tool wraps the existing RagService for document retrieval.
"""
