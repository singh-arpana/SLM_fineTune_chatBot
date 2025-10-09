"""
slm_service.py
SLM (Small Language Model) service using GPT4All for chat responses
"""

import os
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

# GPT4All for local LLM
from gpt4all import GPT4All

from ..config import settings

logger = logging.getLogger(__name__)

class SLMService:
    """Service for handling SLM interactions using GPT4All"""
    
    def __init__(self):
        self.model = None
        self.model_name = settings.SLM_MODEL_NAME
        self.model_path = settings.SLM_MODEL_PATH
        
    async def initialize(self):
        """Initialize the SLM model"""
        try:
            logger.info(f"Initializing SLM model: {self.model_name}")
            
            # Ensure model directory exists
            Path(self.model_path).mkdir(parents=True, exist_ok=True)
            
            # Initialize GPT4All model
            self.model = GPT4All(
                model_name=self.model_name,
                model_path=self.model_path,
                allow_download=True
            )
            
            logger.info("SLM model initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing SLM model: {str(e)}")
            raise
    
    async def generate_response(
        self, 
        query: str, 
        context_documents: List[Dict[str, Any]], 
        conversation_history: Optional[List[Any]] = None
    ) -> Dict[str, Any]:
        """Generate a response using the SLM with context"""
        try:
            if not self.model:
                raise ValueError("SLM model not initialized")
            
            # Build context from retrieved documents
            context = self._build_context(context_documents)
            
            # Build conversation history
            history = self._build_conversation_history(conversation_history)
            
            # Create the prompt
            prompt = self._create_prompt(query, context, history)
            
            # Generate response
            # Keep prompt short; trim context to reduce latency
            response = self.model.generate(
                prompt=prompt,
                max_tokens=min(settings.SLM_MAX_TOKENS, 256),
                temp=min(settings.SLM_TEMPERATURE, 0.5),
                top_k=20,
                top_p=0.85,
                repeat_penalty=1.05,
                repeat_last_n=32,
                n_batch=4
            )
            
            # Calculate confidence based on context relevance
            confidence = self._calculate_confidence(context_documents)
            
            # Extract sources
            sources = self._extract_sources(context_documents)
            
            return {
                "answer": response.strip(),
                "sources": sources,
                "confidence": confidence
            }
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            raise
    
    def _build_context(self, context_documents: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved documents"""
        if not context_documents:
            return "No relevant context found."
        
        context_parts = []
        for i, doc in enumerate(context_documents, 1):
            context_parts.append(
                f"Source {i} (from '{doc.get('document_title', 'Unknown')}'):\n"
                f"{doc['content']}\n"
            )
        
        return "\n".join(context_parts)
    
    def _build_conversation_history(self, history: Optional[List[Any]]) -> str:
        """Build conversation history string from ConversationMessage objects"""
        if not history:
            return ""
        
        history_parts = []
        for entry in history[-10:]:  # Keep last 10 messages (5 exchanges)
            # Handle ConversationMessage objects
            if hasattr(entry, 'role') and hasattr(entry, 'message'):
                if entry.role == "user":
                    history_parts.append(f"User: {entry.message}")
                elif entry.role == "agent":
                    history_parts.append(f"Assistant: {entry.message}")
            # Handle dict format for backward compatibility
            elif isinstance(entry, dict):
                if entry.get("role") == "user":
                    history_parts.append(f"User: {entry.get('message', '')}")
                elif entry.get("role") == "agent":
                    history_parts.append(f"Assistant: {entry.get('message', '')}")
        
        return "\n".join(history_parts) + "\n" if history_parts else ""
    
    def _create_prompt(self, query: str, context: str, history: str) -> str:
        """Create the prompt for the SLM"""
        system_prompt = """You are an AI assistant specialized in HR assessment and recruitment. You help answer questions based on the provided knowledge base. 

Instructions:
1. Use the provided context to answer questions accurately
2. If the context doesn't contain enough information, say so clearly
3. Be professional and helpful in your responses
4. Focus on HR assessment, recruitment, and related topics
5. Cite sources when possible

Context from knowledge base:
{context}

Previous conversation:
{history}

User question: {query}

Assistant:"""

        return system_prompt.format(
            context=context,
            history=history,
            query=query
        )
    
    def _calculate_confidence(self, context_documents: List[Dict[str, Any]]) -> float:
        """Calculate confidence score based on context relevance"""
        if not context_documents:
            return 0.0
        
        # Calculate average similarity score
        scores = [doc.get("score", 0.0) for doc in context_documents]
        avg_score = sum(scores) / len(scores) if scores else 0.0
        
        # Normalize to 0-1 range (assuming scores are already in reasonable range)
        confidence = min(1.0, max(0.0, avg_score))
        
        return round(confidence, 2)
    
    def _extract_sources(self, context_documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract source information from context documents"""
        sources = []
        for doc in context_documents:
            sources.append({
                "document_title": doc.get("document_title", "Unknown"),
                "document_filename": doc.get("document_filename"),
                "chunk_index": doc.get("chunk_index", 0),
                "relevance_score": doc.get("score", 0.0)
            })
        
        return sources
    
    async def get_status(self) -> Dict[str, Any]:
        """Get status of the SLM service"""
        return {
            "model_loaded": self.model is not None,
            "model_name": self.model_name,
            "model_path": self.model_path,
            "max_tokens": settings.SLM_MAX_TOKENS,
            "temperature": settings.SLM_TEMPERATURE
        }
    
    async def test_model(self) -> str:
        """Test the model with a simple query"""
        try:
            if not self.model:
                return "Model not initialized"
            
            test_prompt = "Hello! Please respond with a brief greeting and confirm you're working properly."
            response = self.model.generate(
                prompt=test_prompt,
                max_tokens=50,
                temp=0.7
            )
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Error testing model: {str(e)}")
            return f"Error testing model: {str(e)}"
