"""
Main FastAPI application entry point.
Initializes the AI Coach API server with CORS, routes, and error handlers.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time

from app.api.routes import chat, guided, admin, health, learning_gpt
from admin_question_generation.routes import router as quiz_router
from app.config import settings
from app.utils.logger import logger


# API Description
description = """
## 🎓 Roumsi AI Coach API

AI-powered coaching system for Scrum Master certification using RAG (Retrieval-Augmented Generation).

### Features

* **💬 Free Chat Mode**: Ask any question about Scrum concepts and get personalized answers
* **📚 Guided Learning**: Structured module-based learning with AI-generated questions
* **🎯 Answer Evaluation**: Get detailed feedback on your understanding
* **📊 Source Citations**: Every answer includes references to course materials
* **🔄 Adaptive Learning**: Content adapts to your skill level (beginner/intermediate/advanced)

### Quick Start

1. **Chat**: POST to `/api/v1/chat/` with your question
2. **Guided Question**: POST to `/api/v1/guided/question` to get a module-specific question
3. **Submit Answer**: POST to `/api/v1/guided/answer` to evaluate your response

### Authentication
Currently no authentication required (development mode).
"""

tags_metadata = [
    {
        "name": "learning-gpt",
        "description": "🤖 **Learning GPT Chatbot** - Simple ChatGPT-based learning assistant. No RAG, no documents - pure conversational AI for general learning, homework help, and concept explanations.",
    },
    {
        "name": "chat",
        "description": "💬 **Free Questions Mode** - Chat freely with the AI coach about any course topic. Uses course_id to search course-specific documents.",
    },
    {
        "name": "guided",
        "description": "📚 **Guided Learning Mode** - Structured learning with AI-generated questions for each module. Submit answers for evaluation and track your progress.",
    },
    {
        "name": "admin",
        "description": "⚙️ **Administration** - Manage the AI system: rebuild vector database, check system status, and view logs.",
    },
    {
        "name": "admin-course",
        "description": "📂 **Course Document Management** - Process and index course documents dynamically. Use course_id to manage separate document indexes per course.",
    },
    {
        "name": "admin-quiz",
        "description": "📝 **Quiz Extraction** - Extract quiz questions from DOCX/PDF documents and format them for the platform.",
    },
]

# Create FastAPI app
app = FastAPI(
    title="🎓 Roumsi AI Coach API",
    description=description,
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_tags=tags_metadata,
    contact={
        "name": "Roumsi Learning Platform",
        "url": "http://localhost:5173",
    },
    license_info={
        "name": "Proprietary",
    },
)


# CORS middleware for frontend access
# Supports wildcard "*" in CORS_ORIGINS for universal access
cors_origins = settings.cors_origins_list

# Check if wildcard is present or environment is development
allow_all_origins = (
    "*" in cors_origins or 
    any(origin.strip() == "*" for origin in cors_origins) or
    settings.cors_origins.strip() == "*"
)

if allow_all_origins:
    # Allow all origins (universal access mode)
    # This works for any IP, domain, localhost, or browser
    logger.info("🌐 CORS: Allowing ALL origins (wildcard mode) - works with any IP/domain")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,  # Cannot use credentials with wildcard
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Process-Time", "Content-Disposition", "Content-Type"],
        max_age=3600,  # Cache preflight requests for 1 hour
    )
else:
    # Specific origins mode: use specified origins only
    logger.info(f"🔒 CORS: Allowing specific origins: {cors_origins}")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Process-Time", "Content-Disposition", "Content-Type"],
        max_age=3600,  # Cache preflight requests for 1 hour
    )


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add X-Process-Time header to all responses."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.3f}"
    return response


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "message": str(exc) if settings.debug else "An error occurred"
        }
    )


# Include routers
app.include_router(learning_gpt.router, prefix="/api/v1")  # Learning GPT chatbot (simple ChatGPT)
app.include_router(chat.router, prefix="/api/v1")
app.include_router(guided.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")  # Health check endpoints
app.include_router(quiz_router, prefix="/api/v1")  # Quiz extraction endpoints


@app.get("/")
async def root():
    """API root endpoint."""
    return {
        "name": "Roumsi AI Coach API",
        "version": "1.0.0",
        "status": "healthy",
        "endpoints": {
            "chat": "/api/v1/chat",
            "guided": "/api/v1/guided",
            "admin": "/api/v1/admin",
            "docs": "/api/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": time.time()
    }


@app.get("/cors-info")
async def cors_info():
    """
    Get CORS configuration information.
    Useful for debugging CORS issues.
    """
    cors_origins = settings.cors_origins_list
    allow_all = (
        "*" in cors_origins or 
        any(origin.strip() == "*" for origin in cors_origins) or
        settings.cors_origins.strip() == "*"
    )
    
    return {
        "cors_enabled": True,
        "allow_all_origins": allow_all,
        "configured_origins": cors_origins if not allow_all else ["*"],
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
        "allow_headers": ["*"],
        "expose_headers": ["X-Process-Time", "Content-Disposition", "Content-Type"],
        "allow_credentials": not allow_all,
        "max_age": 3600,
        "note": "CORS is configured to allow all origins when CORS_ORIGINS=* in .env"
    }


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("=" * 60)
    logger.info("Starting Roumsi AI Coach API")
    logger.info("=" * 60)
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"LLM Model: {settings.llm_model}")
    logger.info(f"Embedding Model: {settings.embedding_model}")
    logger.info("=" * 60)
    
    # Try to load vector store
    try:
        from app.services.vector_store import vector_store
        vector_store.load_index()
        logger.info("[OK] Vector store loaded successfully")
    except FileNotFoundError:
        logger.warning("[WARNING] Vector store not found. Please run: POST /api/v1/admin/rebuild-index")
    except Exception as e:
        logger.error(f"[ERROR] Failed to load vector store: {str(e)}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down Roumsi AI Coach API")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.debug,
        log_level="info"
    )
