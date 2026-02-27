"""
RAG Test Harness — LangChain RAG Chain Service
Orchestrates RAG workflows: retrieval from vector store + LLM generation.
"""

import time
import logging
from typing import Any, Optional

import structlog
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.schema import Document

from app.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


# ── Default RAG Prompt ────────────────────────────────────────
RAG_PROMPT_TEMPLATE = """Use the following context to answer the question.
If you cannot answer based on the context, say "I don't have enough information to answer this question."

Context:
{context}

Question: {question}

Answer:"""

RAG_PROMPT = PromptTemplate(
    template=RAG_PROMPT_TEMPLATE,
    input_variables=["context", "question"],
)


class RAGChainService:
    """
    Manages LangChain-based RAG pipeline execution.
    Supports configurable models, embeddings, and vector stores.
    """

    def __init__(self, config_override: Optional[dict[str, Any]] = None):
        self.config = config_override or {}
        self._llm = None
        self._embeddings = None
        self._vectorstore = None
        self._chain = None

    @property
    def llm(self) -> ChatOpenAI:
        if self._llm is None:
            self._llm = ChatOpenAI(
                model=self.config.get("model", settings.rag_model),
                temperature=self.config.get("temperature", settings.rag_temperature),
                max_tokens=self.config.get("max_tokens", settings.rag_max_tokens),
                openai_api_key=self.config.get("api_key", settings.openai_api_key),
            )
        return self._llm

    @property
    def embeddings(self) -> OpenAIEmbeddings:
        if self._embeddings is None:
            self._embeddings = OpenAIEmbeddings(
                model=self.config.get("embedding_model", settings.rag_embedding_model),
                openai_api_key=self.config.get("api_key", settings.openai_api_key),
            )
        return self._embeddings

    @property
    def vectorstore(self) -> Chroma:
        if self._vectorstore is None:
            self._vectorstore = Chroma(
                collection_name=self.config.get("collection", settings.chroma_collection),
                embedding_function=self.embeddings,
                collection_metadata={"hnsw:space": "cosine"},
            )
        return self._vectorstore

    @property
    def chain(self) -> RetrievalQA:
        if self._chain is None:
            retriever = self.vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={"k": self.config.get("top_k", 4)},
            )
            self._chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=retriever,
                return_source_documents=True,
                chain_type_kwargs={"prompt": RAG_PROMPT},
            )
        return self._chain

    async def run_query(self, query: str) -> dict[str, Any]:
        """
        Execute a RAG query and return the result with metadata.

        Returns:
            {
                "answer": str,
                "retrieved_contexts": list[str],
                "source_documents": list[dict],
                "latency_ms": float,
                "tool_calls": list[dict] | None,
            }
        """
        start = time.perf_counter()

        try:
            result = await self.chain.ainvoke({"query": query})
            elapsed_ms = (time.perf_counter() - start) * 1000

            source_docs = result.get("source_documents", [])
            contexts = [doc.page_content for doc in source_docs]
            source_info = [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                }
                for doc in source_docs
            ]

            return {
                "answer": result.get("result", ""),
                "retrieved_contexts": contexts,
                "source_documents": source_info,
                "latency_ms": round(elapsed_ms, 2),
                "tool_calls": None,  # Extended in tool-use scenarios
            }
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.error("RAG query failed", query=query[:100], error=str(e))
            return {
                "answer": f"Error: {str(e)}",
                "retrieved_contexts": [],
                "source_documents": [],
                "latency_ms": round(elapsed_ms, 2),
                "tool_calls": None,
                "error": str(e),
            }

    async def add_documents(self, documents: list[dict[str, Any]]) -> int:
        """
        Add documents to the vector store.
        Each document should have 'content' and optional 'metadata' keys.
        """
        docs = [
            Document(
                page_content=doc["content"],
                metadata=doc.get("metadata", {}),
            )
            for doc in documents
        ]
        ids = await self.vectorstore.aadd_documents(docs)
        logger.info("Documents added to vector store", count=len(ids))
        return len(ids)


def get_rag_chain(config_override: Optional[dict[str, Any]] = None) -> RAGChainService:
    """Factory to create a RAG chain service with optional config overrides."""
    return RAGChainService(config_override=config_override)
