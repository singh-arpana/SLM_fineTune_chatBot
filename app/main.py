"""
SLM Chatbot API - Main FastAPI Application
A lightweight AI-driven chatbot system for HR assessment domain
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
from typing import List, Optional
import logging

from .config import settings
from .services.slm_service import SLMService
from .services.kb_loader import KnowledgeBase
from .models.schemas import ChatRequest, ChatResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="SLM Chatbot API",
    description="A lightweight AI-driven chatbot system for HR assessment domain",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
kb = KnowledgeBase()
slm_service = SLMService()

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting SLM Chatbot API...")
    
    # Ensure KB file directory exists
    os.makedirs(os.path.dirname(settings.KB_FILE_PATH), exist_ok=True)
    
    # Initialize SLM service
    await slm_service.initialize()
    
    logger.info("SLM Chatbot API started successfully!")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "SLM Chatbot API is running!", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "kb_file": settings.KB_FILE_PATH,
        "slm_service": await slm_service.get_status()
    }

# Removed upload endpoints to enforce static KB usage

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with the AI assistant"""
    try:
        q = (request.query or "").strip()
        if not q:
            raise HTTPException(status_code=400, detail="Query must be a non-empty string")

        # Try direct-answer heuristics first
        try:
            direct = kb.direct_answer(q)
        except FileNotFoundError:
            logger.error(f"KB file missing at {settings.KB_FILE_PATH}")
            raise HTTPException(status_code=500, detail="Knowledge base file is missing. Please add the file and restart.")

        if direct:
            return ChatResponse(response=direct, confidence=1.0)

        # Otherwise retrieve relevant snippets from the static KB
        relevant_docs = kb.retrieve(q)
        if not relevant_docs:
            return ChatResponse(response="Sorry, we do not have an answer for this.", confidence=0.0)

        # Generate response using SLM
        response = await slm_service.generate_response(
            query=q,
            context_documents=relevant_docs,
            conversation_history=[]
        )

        return ChatResponse(
            response=response["answer"],
            confidence=response["confidence"]
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating response: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}")

# Removed KB management endpoints

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
