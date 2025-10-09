"""
file name- main.py
SLM Chatbot API - Main FastAPI Application
A lightweight AI-driven chatbot system for HR assessment domain
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
import time
from typing import List, Optional
import logging

from .config import settings
from .services.slm_service import SLMService
from .services.kb_loader import KnowledgeBase
from .models.schemas import ChatRequest, ChatResponse, ConversationMessage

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

# Timeout configuration (30 seconds) - can be overridden by settings
CONVERSATION_TIMEOUT = getattr(settings, 'CONVERSATION_TIMEOUT', 30.0)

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

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with the AI assistant using conversation format"""
    try:
        current_time = time.time()
        
        # Get the user's current statement
        user_statement = (request.statement or "").strip()
        
        # Check for timeout (30 seconds since last activity)
        if request.last_activity_time and (current_time - request.last_activity_time) > CONVERSATION_TIMEOUT:
            # Timeout occurred - end conversation
            updated_conversation = request.conversation.copy()
            timeout_message = "Since I haven't heard back, I'll go ahead and close this chat. Have a great day!"
            updated_conversation.append(ConversationMessage(role="agent", message=timeout_message))
            
            return ChatResponse(
                statement="",
                conversation=updated_conversation,
                completed=True
            )
        
        # Check if this is a new conversation (empty statement and minimal history)
        if not user_statement:
            # Return the default opening message
            return ChatResponse(
                statement="",
                conversation=[ConversationMessage(role="agent", message="Hi! How may I help you today?")],
                completed=False
            )
        
        # Check if this is a closing response
        closing_phrases = [
            "thanks", "thank you", "thankyou", "thnx", "ty",
            "done", "okay", "ok", "k", 
            "that's all", "that's it", "thats all", "thats it",
            "goodbye", "bye", "good bye", "see you", 
            "have a good day", "have a great day", "have a nice day",
            "no more questions", "nothing else", "i'm good", "im good",
            "all set", "that helps", "got it"
        ]
        
        # Check if user statement is a closing phrase (not a question)
        user_lower = user_statement.lower()
        is_closing = any(phrase in user_lower for phrase in closing_phrases)
        is_question = "?" in user_statement or any(q in user_lower for q in ["what", "how", "when", "where", "why", "who", "which", "can", "could", "would", "should", "is", "are", "do", "does"])
        
        if is_closing and not is_question:
            # End the conversation politely
            updated_conversation = request.conversation.copy()
            updated_conversation.append(ConversationMessage(role="user", message=user_statement))
            updated_conversation.append(ConversationMessage(role="agent", message="I'm glad I could help. Have a great day!"))
            
            return ChatResponse(
                statement=user_statement,
                conversation=updated_conversation,
                completed=True
            )
        
        # Add user's statement to conversation
        updated_conversation = request.conversation.copy()
        updated_conversation.append(ConversationMessage(role="user", message=user_statement))
        
        # Try direct-answer heuristics first
        try:
            direct = kb.direct_answer(user_statement)
        except FileNotFoundError:
            logger.error(f"KB file missing at {settings.KB_FILE_PATH}")
            raise HTTPException(
                status_code=500, 
                detail="Knowledge base file is missing. Please add the file and restart."
            )

        if direct:
            # Add direct answer to conversation
            updated_conversation.append(ConversationMessage(role="agent", message=direct))
            return ChatResponse(
                statement=user_statement,
                conversation=updated_conversation,
                completed=False
            )

        # Otherwise retrieve relevant snippets from the static KB
        relevant_docs = kb.retrieve(user_statement)
        if not relevant_docs:
            # Add fallback response to conversation
            fallback_response = "Sorry, we do not have an answer for this."
            updated_conversation.append(ConversationMessage(role="agent", message=fallback_response))
            return ChatResponse(
                statement=user_statement,
                conversation=updated_conversation,
                completed=False
            )

        # Generate response using SLM with conversation history
        response = await slm_service.generate_response(
            query=user_statement,
            context_documents=relevant_docs,
            conversation_history=request.conversation
        )

        # Add SLM response to conversation
        updated_conversation.append(ConversationMessage(role="agent", message=response["answer"]))

        return ChatResponse(
            statement=user_statement,
            conversation=updated_conversation,
            completed=False
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating response: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )