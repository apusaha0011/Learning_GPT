"""
Admin API routes for system management.
Handles document processing, index rebuilding, and system status.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field

from app.services.document_processor import DocumentProcessor
from app.services.vector_store import vector_store
from app.services.course_vector_store import course_vector_store
from app.config import settings
from app.utils.logger import logger


router = APIRouter(prefix="/admin", tags=["admin"])


class ProcessingStatus(BaseModel):
    """Document processing status."""
    status: str
    message: str
    total_chunks: int = 0
    total_modules: int = 0


class VectorStoreStats(BaseModel):
    """Vector store statistics."""
    total_chunks: int
    unique_sources: int
    skill_levels: list
    index_size_mb: float


# ============================================
# Course-based Document Processing Models
# ============================================

class ProcessCourseDocumentsRequest(BaseModel):
    """Request to process documents for a course."""
    file_paths: List[str] = Field(
        ...,
        description="List of document URLs or local paths to process",
        examples=[
            [
                "http://10.10.7.57:5000/storage/documents/doc_1.pdf",
                "http://10.10.7.57:5000/storage/documents/doc_2.pdf"
            ]
        ]
    )
    course_id: str = Field(
        ...,
        description="Unique course identifier",
        examples=["course_scrum_101"]
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "file_paths": [
                    "http://10.10.7.57:5000/storage/documents/doc_1768165795160-758718260.pdf",
                    "http://10.10.7.57:5000/storage/documents/doc_1768165762845-273426185.pdf",
                    "http://10.10.7.57:5000/storage/documents/doc_1768165744459-592399068.pdf"
                ],
                "course_id": "course_scrum_master_2024"
            }
        }


class CourseProcessingResponse(BaseModel):
    """Response from course document processing."""
    status: str = Field(..., description="Processing status (success/error)")
    message: str = Field(..., description="Status message")
    course_id: str = Field(..., description="Course identifier")
    total_files: Optional[int] = Field(None, description="Total files submitted")
    new_files_processed: Optional[int] = Field(None, description="New files processed")
    total_chunks: Optional[int] = Field(None, description="Total chunks in index")
    errors: Optional[List[str]] = Field(None, description="Any errors encountered")


class CourseStatsResponse(BaseModel):
    """Course statistics response."""
    status: str
    course_id: str
    total_chunks: Optional[int] = None
    total_documents: Optional[int] = None
    documents: Optional[List[str]] = None
    index_path: Optional[str] = None


def rebuild_index_background():
    """Background task to rebuild vector index."""
    try:
        logger.info("Starting background index rebuild...")
        
        # Process documents
        processor = DocumentProcessor()
        chunks = processor.process_all_documents()
        logger.info(f"Processed {len(chunks)} chunks from documents")
        
        # Build vector index
        vector_store.build_index(chunks)
        logger.info("Vector index rebuilt successfully")
        
    except Exception as e:
        logger.error(f"Background index rebuild failed: {str(e)}", exc_info=True)


@router.post("/rebuild-index", response_model=ProcessingStatus)
async def rebuild_index(background_tasks: BackgroundTasks):
    """
    Rebuild the vector database from source documents.
    
    **Warning:** This is a long-running operation (30-60 seconds).
    The task runs in the background.
    
    **Use cases:**
    - After updating course materials
    - Initial system setup
    - Fixing corrupted index
    """
    try:
        # Start rebuild in background
        background_tasks.add_task(rebuild_index_background)
        
        return ProcessingStatus(
            status="processing",
            message="Index rebuild started in background. Check /admin/status for progress."
        )
        
    except Exception as e:
        logger.error(f"Failed to start index rebuild: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_system_status():
    """
    Get system status and statistics.
    
    **Returns:**
    - Vector store statistics
    - Configuration details
    - System health
    """
    try:
        # Get vector store stats
        stats = vector_store.get_statistics()
        
        return {
            "status": "healthy",
            "vector_store": {
                "initialized": stats is not None,
                "total_chunks": stats.get("total_chunks", 0) if stats else 0,
                "unique_sources": stats.get("unique_sources", 0) if stats else 0,
                "skill_levels": stats.get("skill_levels", []) if stats else []
            },
            "configuration": {
                "llm_model": settings.llm_model,
                "embedding_model": settings.embedding_model,
                "chunk_size": settings.chunk_size,
                "top_k_results": settings.top_k_results
            },
            "modules": len(settings.module_metadata)
        }
        
    except Exception as e:
        logger.error(f"Status check error: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@router.post("/process-documents", response_model=ProcessingStatus)
async def process_documents():
    """
    Process all source documents and extract chunks.
    
    **Note:** This only processes documents, it doesn't build the vector index.
    Use /rebuild-index to do both.
    """
    try:
        processor = DocumentProcessor()
        chunks = processor.process_all_documents()
        
        unique_sources = set(chunk.get("source", "") for chunk in chunks)
        
        return ProcessingStatus(
            status="completed",
            message=f"Successfully processed documents",
            total_chunks=len(chunks),
            total_modules=len(unique_sources)
        )
        
    except Exception as e:
        logger.error(f"Document processing error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process documents: {str(e)}"
        )


@router.get("/logs")
async def get_recent_logs(lines: int = 50):
    """
    Get recent log entries.
    
    **Parameters:**
    - lines: Number of recent log lines to return (default: 50, max: 500)
    """
    try:
        lines = min(lines, 500)  # Cap at 500 lines
        
        log_file = settings.base_dir / "logs" / "ai_coach.log"
        
        if not log_file.exists():
            return {"logs": [], "message": "No log file found"}
        
        with open(log_file, "r", encoding="utf-8") as f:
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:]
        
        return {
            "logs": [line.strip() for line in recent_lines],
            "total_lines": len(recent_lines)
        }
        
    except Exception as e:
        logger.error(f"Log retrieval error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# Course-based Document Processing Endpoints
# ============================================

@router.post("/course/process-documents", response_model=CourseProcessingResponse, tags=["admin-course"])
async def process_course_documents(request: ProcessCourseDocumentsRequest):
    """
    Process documents and build vector index for a specific course.
    
    **This is the main API for dynamic document processing.**
    
    **Workflow:**
    1. Downloads documents from provided URLs
    2. Extracts text from DOCX/PDF files
    3. Chunks text for semantic search
    4. Builds/updates FAISS vector index for the course
    5. New documents are added incrementally (existing ones are skipped)
    
    **Request Body:**
    ```json
    {
        "file_paths": [
            "http://10.10.7.57:5000/storage/documents/doc_123.pdf",
            "http://10.10.7.57:5000/storage/documents/doc_456.pdf"
        ],
        "course_id": "course_scrum_master_2024"
    }
    ```
    
    **Response:**
    ```json
    {
        "status": "success",
        "message": "Processed and indexed documents for course course_scrum_master_2024",
        "course_id": "course_scrum_master_2024",
        "total_files": 2,
        "new_files_processed": 2,
        "total_chunks": 150,
        "errors": null
    }
    ```
    
    **Note:** 
    - Already indexed documents are automatically skipped
    - Index is rebuilt when new documents are added
    - Use this endpoint when new documents are uploaded to a course
    """
    try:
        logger.info(f"Processing documents for course: {request.course_id}")
        logger.info(f"Files to process: {len(request.file_paths)}")
        
        result = course_vector_store.process_documents(
            file_paths=request.file_paths,
            course_id=request.course_id
        )
        
        return CourseProcessingResponse(**result)
        
    except Exception as e:
        logger.error(f"Course document processing error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process documents: {str(e)}"
        )


@router.get("/course/{course_id}/status", response_model=CourseStatsResponse, tags=["admin-course"])
async def get_course_status(course_id: str):
    """
    Get vector store status for a specific course.
    
    **Returns:**
    - Number of indexed chunks
    - List of indexed documents
    - Index path
    """
    try:
        stats = course_vector_store.get_course_statistics(course_id)
        return CourseStatsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Course status error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/courses", tags=["admin-course"])
async def list_indexed_courses():
    """
    List all courses that have been indexed.
    
    **Returns:**
    - List of course IDs with indexes
    """
    try:
        courses = course_vector_store.list_courses()
        return {
            "courses": courses,
            "total": len(courses)
        }
        
    except Exception as e:
        logger.error(f"List courses error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/course/{course_id}", tags=["admin-course"])
async def delete_course_index(course_id: str):
    """
    Delete the vector index for a course.
    
    **Warning:** This permanently deletes the course index.
    You will need to reprocess documents to recreate it.
    """
    try:
        success = course_vector_store.delete_course_index(course_id)
        
        if success:
            return {
                "status": "success",
                "message": f"Deleted index for course {course_id}"
            }
        else:
            raise HTTPException(
                status_code=404,
                detail=f"Course {course_id} not found or could not be deleted"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete course error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
