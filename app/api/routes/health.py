"""
Health Check and System Status Endpoints
For monitoring, load balancers, and debugging
"""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.services.vector_store import vector_store
from app.utils.logger import logger

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """
    Comprehensive health check.
    
    Checks:
    - API is running ✅
    - Vector store is loaded
    - Embedding model available
    
    Returns:
        200: System healthy or degraded
        500: System unhealthy
    """
    system_status = {
        "status": "healthy",
        "checks": {}
    }
    
    is_healthy = True
    
    # Check vector store
    try:
        index_loaded = vector_store.index is not None
        metadata_loaded = len(vector_store.metadata) > 0
        
        if index_loaded and metadata_loaded:
            system_status["checks"]["vector_store"] = {
                "status": "ok",
                "chunks": len(vector_store.metadata),
                "dimension": vector_store.dimension
            }
        elif index_loaded:
            system_status["checks"]["vector_store"] = {
                "status": "degraded",
                "reason": "Index loaded but metadata missing"
            }
            system_status["status"] = "degraded"
        else:
            system_status["checks"]["vector_store"] = {
                "status": "not_loaded",
                "reason": "Index not initialized. Run document processor."
            }
            system_status["status"] = "degraded"
            
    except Exception as e:
        logger.error(f"Health check - vector store error: {e}")
        system_status["checks"]["vector_store"] = {
            "status": "error",
            "error": str(e)
        }
        system_status["status"] = "unhealthy"
        is_healthy = False
    
    # Check embedding model
    try:
        model_loaded = vector_store.embedding_model is not None
        
        if model_loaded:
            system_status["checks"]["embedding_model"] = {
                "status": "ok",
                "model": vector_store.embedding_model_name
            }
        else:
            system_status["checks"]["embedding_model"] = {
                "status": "not_loaded",
                "reason": "Will load on first request"
            }
            
    except Exception as e:
        logger.error(f"Health check - embedding model error: {e}")
        system_status["checks"]["embedding_model"] = {
            "status": "error",
            "error": str(e)
        }
    
    # Check OpenAI API (lightweight check - don't actually call API)
    try:
        from app.config import settings
        api_key_set = bool(settings.openai_api_key and len(settings.openai_api_key) > 0)
        
        if api_key_set:
            system_status["checks"]["openai_api"] = {
                "status": "configured",
                "model": settings.llm_model
            }
        else:
            system_status["checks"]["openai_api"] = {
                "status": "not_configured",
                "reason": "API key not set"
            }
            system_status["status"] = "unhealthy"
            is_healthy = False
            
    except Exception as e:
        logger.error(f"Health check - OpenAI config error: {e}")
        system_status["checks"]["openai_api"] = {
            "status": "error",
            "error": str(e)
        }
        system_status["status"] = "unhealthy"
        is_healthy = False
    
    # Return appropriate status code
    status_code = status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    
    return JSONResponse(content=system_status, status_code=status_code)


@router.get("/ready")
async def readiness_check():
    """
    Readiness probe for Kubernetes/load balancers.
    
    Returns 200 only if system is ready to handle requests.
    Returns 503 if not ready yet.
    """
    # Check if vector store loaded
    if vector_store.index is None or not vector_store.metadata:
        return JSONResponse(
            content={
                "ready": False,
                "reason": "Vector store not loaded. System initializing."
            },
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    
    # Check if OpenAI API key configured
    from app.config import settings
    if not settings.openai_api_key:
        return JSONResponse(
            content={
                "ready": False,
                "reason": "OpenAI API key not configured"
            },
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    
    return {"ready": True}


@router.get("/live")
async def liveness_check():
    """
    Liveness probe for Kubernetes.
    
    Simple check that API is running.
    Always returns 200 unless server is completely dead.
    """
    return {"alive": True}
