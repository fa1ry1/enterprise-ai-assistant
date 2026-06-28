"""Agent module: LangGraph-based ReAct agent with tools and RAG.

Architecture:
    agent/
    ├── tools/          # Tool implementations (weather, time, calculator, RAG)
    ├── llm.py          # LLM factory (real API or mock mode)
    └── graph.py        # LangGraph StateGraph workflow

The agent decides automatically whether to use tools (weather, time, calculator)
or RAG (document search) based on the user's question.
"""
