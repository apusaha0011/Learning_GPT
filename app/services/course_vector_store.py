"""
Course-based Vector Store Service using FAISS for semantic search.
Supports multiple courses with separate vector indexes per course_id.
"""

import json
import io
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np
import requests

try:
    import faiss
except ImportError:
    faiss = None

from sentence_transformers import SentenceTransformer
from docx import Document
from pypdf import PdfReader

from app.config import settings
from app.utils.logger import logger


class CourseVectorStore:
    """FAISS-based vector store with per-course indexes."""
    
    def __init__(self):
        """Initialize vector store."""
        self.embedding_model_name = settings.embedding_model
        self.base_path = Path(settings.vector_store_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        self.embedding_model: Optional[SentenceTransformer] = None
        self.dimension: int = 384  # Default for all-MiniLM-L6-v2
        
        # Cache for loaded course indexes
        self._course_indexes: Dict[str, Dict[str, Any]] = {}
        
        # Chunk settings
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
    
    def _get_course_path(self, course_id: str) -> Path:
        """Get path for course-specific index."""
        course_path = self.base_path / f"course_{course_id}"
        course_path.mkdir(parents=True, exist_ok=True)
        return course_path
    
    def _get_index_path(self, course_id: str) -> Path:
        """Get path for course FAISS index."""
        return self._get_course_path(course_id) / "faiss_index.bin"
    
    def _get_metadata_path(self, course_id: str) -> Path:
        """Get path for course metadata."""
        return self._get_course_path(course_id) / "metadata.json"
    
    def _load_embedding_model(self):
        """Load or initialize the sentence transformer model."""
        if self.embedding_model is None:
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            self.dimension = self.embedding_model.get_sentence_embedding_dimension()
            logger.info(f"Embedding dimension: {self.dimension}")
    
    def download_file(self, url: str) -> Optional[bytes]:
        """Download file from URL."""
        try:
            logger.info(f"Downloading file from: {url}")
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Failed to download file from {url}: {str(e)}")
            return None
    
    def extract_text_from_docx(self, content: bytes) -> str:
        """Extract text from DOCX file."""
        try:
            doc = Document(io.BytesIO(content))
            text_parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    if any(cells):
                        text_parts.append(" | ".join(cells))
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"Failed to extract text from DOCX: {str(e)}")
            return ""
    
    def extract_text_from_pdf(self, content: bytes) -> str:
        """Extract text from PDF file."""
        try:
            pdf_reader = PdfReader(io.BytesIO(content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            logger.error(f"Failed to extract text from PDF: {str(e)}")
            return ""
    
    def extract_text_from_file(self, file_path: str) -> str:
        """Extract text from file (URL or local path)."""
        if file_path.startswith("http://") or file_path.startswith("https://"):
            content = self.download_file(file_path)
            if not content:
                return ""
            
            if file_path.lower().endswith(".docx"):
                return self.extract_text_from_docx(content)
            elif file_path.lower().endswith(".pdf"):
                return self.extract_text_from_pdf(content)
            else:
                # Try PDF first, then DOCX
                text = self.extract_text_from_pdf(content)
                if not text:
                    text = self.extract_text_from_docx(content)
                return text
        else:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"File not found: {file_path}")
                return ""
            
            with open(path, "rb") as f:
                content = f.read()
            
            if path.suffix.lower() == ".docx":
                return self.extract_text_from_docx(content)
            elif path.suffix.lower() == ".pdf":
                return self.extract_text_from_pdf(content)
            else:
                logger.warning(f"Unknown file type: {file_path}")
                return ""
    
    def chunk_text(self, text: str, source: str) -> List[Dict[str, Any]]:
        """Split text into chunks with overlap."""
        chunks = []
        start = 0
        chunk_id = 0
        text_length = len(text)
        
        if text_length == 0:
            return chunks
        
        while start < text_length:
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < text_length:
                boundaries = [
                    text.rfind('. ', start, end),
                    text.rfind('? ', start, end),
                    text.rfind('! ', start, end),
                    text.rfind('\n\n', start, end)
                ]
                valid_boundaries = [b for b in boundaries if b > start]
                if valid_boundaries:
                    end = max(valid_boundaries) + 1
            
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunk = {
                    "text": chunk_text,
                    "chunk_id": chunk_id,
                    "source": source,
                    "start_char": start,
                    "end_char": end
                }
                chunks.append(chunk)
                chunk_id += 1
            
            if end >= text_length:
                break
            
            new_start = end - self.chunk_overlap
            start = new_start if new_start > start else start + 1
        
        return chunks
    
    def process_documents(self, file_paths: List[str], course_id: str) -> Dict[str, Any]:
        """
        Process documents and build/update vector index for a course.
        
        Args:
            file_paths: List of file URLs or local paths
            course_id: Unique course identifier
            
        Returns:
            Processing result with statistics
        """
        logger.info(f"Processing {len(file_paths)} documents for course: {course_id}")
        
        # Load existing chunks if any
        existing_chunks = self._load_course_metadata(course_id)
        existing_sources = set(chunk.get("source", "") for chunk in existing_chunks)
        
        all_chunks = existing_chunks.copy()
        new_files_processed = 0
        errors = []
        
        for file_path in file_paths:
            # Check if already processed
            if file_path in existing_sources:
                logger.info(f"File already indexed, skipping: {file_path}")
                continue
            
            try:
                # Extract text
                text = self.extract_text_from_file(file_path)
                if not text:
                    errors.append(f"Failed to extract text from: {file_path}")
                    continue
                
                # Chunk text
                chunks = self.chunk_text(text, file_path)
                
                # Add course_id to each chunk
                for chunk in chunks:
                    chunk["course_id"] = course_id
                
                all_chunks.extend(chunks)
                new_files_processed += 1
                logger.info(f"Processed {file_path}: {len(chunks)} chunks")
                
            except Exception as e:
                error_msg = f"Error processing {file_path}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        if not all_chunks:
            return {
                "status": "error",
                "message": "No chunks created",
                "course_id": course_id,
                "errors": errors
            }
        
        # Build vector index
        self._build_course_index(course_id, all_chunks)
        
        return {
            "status": "success",
            "message": f"Processed and indexed documents for course {course_id}",
            "course_id": course_id,
            "total_files": len(file_paths),
            "new_files_processed": new_files_processed,
            "total_chunks": len(all_chunks),
            "errors": errors if errors else None
        }
    
    def _load_course_metadata(self, course_id: str) -> List[Dict[str, Any]]:
        """Load existing metadata for a course."""
        metadata_path = self._get_metadata_path(course_id)
        if metadata_path.exists():
            try:
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load metadata for course {course_id}: {e}")
        return []
    
    def _build_course_index(self, course_id: str, chunks: List[Dict[str, Any]]):
        """Build FAISS index for a course."""
        logger.info(f"Building FAISS index for course {course_id} with {len(chunks)} chunks")
        
        # Load embedding model
        self._load_embedding_model()
        
        # Extract texts
        texts = [chunk["text"] for chunk in chunks]
        
        # Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings)
        
        # Create FAISS index
        logger.info("Creating FAISS index...")
        index = faiss.IndexFlatIP(self.dimension)
        index.add(embeddings.astype('float32'))
        
        # Save index
        index_path = self._get_index_path(course_id)
        faiss.write_index(index, str(index_path))
        
        # Save metadata
        metadata_path = self._get_metadata_path(course_id)
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)
        
        # Update cache
        self._course_indexes[course_id] = {
            "index": index,
            "metadata": chunks
        }
        
        logger.info(f"Index built and saved for course {course_id}")
    
    def _load_course_index(self, course_id: str) -> bool:
        """Load course index into cache."""
        if course_id in self._course_indexes:
            return True
        
        index_path = self._get_index_path(course_id)
        metadata_path = self._get_metadata_path(course_id)
        
        if not index_path.exists() or not metadata_path.exists():
            logger.warning(f"Index not found for course {course_id}")
            return False
        
        try:
            self._load_embedding_model()
            index = faiss.read_index(str(index_path))
            
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            self._course_indexes[course_id] = {
                "index": index,
                "metadata": metadata
            }
            
            logger.info(f"Loaded index for course {course_id}: {index.ntotal} vectors")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load index for course {course_id}: {e}")
            return False
    
    def search(
        self,
        query: str,
        course_id: str,
        top_k: int = None,
        skill_level: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks in a specific course.
        
        Args:
            query: Search query
            course_id: Course to search in
            top_k: Number of results
            skill_level: Optional difficulty filter
            
        Returns:
            List of matching chunks with scores
        """
        if not query or not query.strip():
            logger.warning("Empty query provided")
            return []
        
        query = query.strip()[:1000]
        
        if top_k is None:
            top_k = settings.top_k_results
        
        # Load course index
        if not self._load_course_index(course_id):
            logger.error(f"No index found for course {course_id}")
            return []
        
        # Ensure embedding model is loaded
        self._load_embedding_model()
        
        try:
            course_data = self._course_indexes[course_id]
            index = course_data["index"]
            metadata = course_data["metadata"]
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode(
                [query],
                convert_to_numpy=True
            )
            faiss.normalize_L2(query_embedding)
            
            # Search
            search_k = top_k * 3 if skill_level else top_k
            distances, indices = index.search(query_embedding.astype('float32'), search_k)
            
            # Collect results
            results = []
            for idx, (distance, index_id) in enumerate(zip(distances[0], indices[0])):
                if index_id >= len(metadata):
                    continue
                
                chunk = metadata[index_id].copy()
                chunk["relevance"] = float(distance)
                chunk["rank"] = idx + 1
                
                # Apply skill level filter (only if chunk has difficulty metadata)
                if skill_level and "difficulty" in chunk and chunk["difficulty"] != skill_level:
                    continue
                
                results.append(chunk)
                
                if len(results) >= top_k:
                    break
            
            logger.info(f"Found {len(results)} results for query in course {course_id}")
            return results
            
        except Exception as e:
            logger.error(f"Search error for course {course_id}: {e}")
            return []
    
    def get_course_statistics(self, course_id: str) -> Dict[str, Any]:
        """Get statistics for a specific course."""
        if not self._load_course_index(course_id):
            return {
                "status": "not_initialized",
                "course_id": course_id
            }
        
        course_data = self._course_indexes[course_id]
        metadata = course_data["metadata"]
        
        sources = set(chunk.get("source", "") for chunk in metadata)
        
        return {
            "status": "initialized",
            "course_id": course_id,
            "total_chunks": len(metadata),
            "total_documents": len(sources),
            "documents": list(sources),
            "index_path": str(self._get_index_path(course_id))
        }
    
    def list_courses(self) -> List[str]:
        """List all indexed courses."""
        courses = []
        for path in self.base_path.iterdir():
            if path.is_dir() and path.name.startswith("course_"):
                course_id = path.name.replace("course_", "")
                courses.append(course_id)
        return courses
    
    def delete_course_index(self, course_id: str) -> bool:
        """Delete course index and metadata."""
        try:
            course_path = self._get_course_path(course_id)
            if course_path.exists():
                import shutil
                shutil.rmtree(course_path)
                
                if course_id in self._course_indexes:
                    del self._course_indexes[course_id]
                
                logger.info(f"Deleted index for course {course_id}")
                return True
        except Exception as e:
            logger.error(f"Failed to delete course {course_id}: {e}")
        return False


# Global instance
course_vector_store = CourseVectorStore()
