"""
Vector Store Service using FAISS for semantic search.
Generates embeddings and performs similarity search on course materials.
"""

import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np

try:
    import faiss
except ImportError:
    faiss = None

from sentence_transformers import SentenceTransformer

from app.config import settings
from app.utils.logger import logger


class VectorStore:
    """FAISS-based vector store for semantic search."""
    
    def __init__(self):
        """Initialize vector store."""
        self.embedding_model_name = settings.embedding_model
        self.vector_store_path = Path(settings.vector_store_path)
        self.vector_store_path.mkdir(parents=True, exist_ok=True)
        
        self.index_path = self.vector_store_path / "faiss_index.bin"
        self.metadata_path = self.vector_store_path / "metadata.json"
        self.model_path = self.vector_store_path / "embedding_model.pkl"
        
        self.embedding_model: Optional[SentenceTransformer] = None
        self.index: Optional[faiss.Index] = None
        self.metadata: List[Dict[str, Any]] = []
        self.dimension: int = 384  # Default for all-MiniLM-L6-v2
        
    def _load_embedding_model(self):
        """Load or initialize the sentence transformer model."""
        if self.embedding_model is None:
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            self.dimension = self.embedding_model.get_sentence_embedding_dimension()
            logger.info(f"Embedding dimension: {self.dimension}")
    
    def build_index(self, chunks: List[Dict[str, Any]], force_rebuild: bool = False):
        """
        Build FAISS index from document chunks.
        
        Args:
            chunks: List of document chunks with text and metadata
            force_rebuild: Force rebuild even if index exists
        """
        # Check if index already exists
        if not force_rebuild and self.index_path.exists() and self.metadata_path.exists():
            logger.info("Index already exists. Loading from disk...")
            self.load_index()
            return
        
        logger.info(f"Building FAISS index from {len(chunks)} chunks")
        
        # Load embedding model
        self._load_embedding_model()
        
        # Extract texts and metadata
        texts = [chunk["text"] for chunk in chunks]
        self.metadata = chunks
        
        # Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        
        # Create FAISS index
        logger.info("Creating FAISS index...")
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner product (cosine similarity)
        self.index.add(embeddings.astype('float32'))
        
        logger.info(f"Index built with {self.index.ntotal} vectors")
        
        # Save to disk
        self.save_index()
    
    def save_index(self):
        """Save FAISS index and metadata to disk."""
        logger.info("Saving FAISS index and metadata...")
        
        # Save FAISS index
        if self.index is not None:
            faiss.write_index(self.index, str(self.index_path))
        
        # Save metadata
        with open(self.metadata_path, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Index saved to {self.index_path}")
        logger.info(f"Metadata saved to {self.metadata_path}")
    
    def load_index(self):
        """Load FAISS index and metadata from disk."""
        logger.info("Loading FAISS index from disk...")
        
        # Load embedding model
        self._load_embedding_model()
        
        # Load FAISS index
        if self.index_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            logger.info(f"Loaded index with {self.index.ntotal} vectors")
        else:
            raise FileNotFoundError(f"Index not found at {self.index_path}")
        
        # Load metadata
        if self.metadata_path.exists():
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            logger.info(f"Loaded metadata for {len(self.metadata)} chunks")
        else:
            raise FileNotFoundError(f"Metadata not found at {self.metadata_path}")
    
    def search(
        self,
        query: str,
        top_k: int = None,
        skill_level: Optional[str] = None,
        module_filter: Optional[int] = None,
        program_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks using semantic similarity.
        
        Args:
            query: Search query
            top_k: Number of results to return
            skill_level: Filter by difficulty level (optional)
            module_filter: Filter by module number (optional)
            program_filter: Filter by program/course ID (optional)
            
        Returns:
            List of matching chunks with scores
        """
        # Validate query
        if not query or not query.strip():
            logger.warning("Empty query provided to vector store")
            return []
        
        # Sanitize query
        query = query.strip()[:1000]  # Max 1000 chars
        
        if top_k is None:
            top_k = settings.top_k_results
        
        # Ensure index is loaded
        if self.index is None:
            try:
                self.load_index()
            except FileNotFoundError:
                logger.error("Vector store index not loaded. Please build index first.")
                return []
        
        # Ensure embedding model is loaded
        if self.embedding_model is None:
            logger.error("Embedding model not loaded")
            return []
        
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode(
                [query],
                convert_to_numpy=True
            )
            faiss.normalize_L2(query_embedding)
            
            # Search
            # Request more results for filtering
            search_k = top_k * 3 if (skill_level or module_filter or program_filter) else top_k
            distances, indices = self.index.search(query_embedding.astype('float32'), search_k)
            
            # Collect results
            results = []
            for idx, (distance, index) in enumerate(zip(distances[0], indices[0])):
                if index >= len(self.metadata):
                    continue
                
                chunk = self.metadata[index].copy()
                chunk["relevance"] = float(distance)
                chunk["rank"] = idx + 1
                
                # Apply filters dynamically
                if skill_level and chunk.get("difficulty") != skill_level:
                    continue
                
                if module_filter is not None and chunk.get("module_number") != module_filter:
                    continue
                
                # Only filter by program if chunks have program_id metadata
                if program_filter and "program_id" in chunk and chunk.get("program_id") != program_filter:
                    continue
                
                results.append(chunk)
                
                # Stop if we have enough results
                if len(results) >= top_k:
                    break
            
            logger.info(f"Found {len(results)} relevant chunks for query: '{query[:50]}...'")
            return results
            
        except Exception as e:
            logger.error(f"Error during vector search: {str(e)}", exc_info=True)
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get vector store statistics."""
        if self.index is None:
            try:
                self.load_index()
            except FileNotFoundError:
                return {"status": "not_initialized"}
        
        stats = {
            "status": "initialized",
            "total_vectors": self.index.ntotal if self.index else 0,
            "dimension": self.dimension,
            "total_chunks": len(self.metadata),
            "embedding_model": self.embedding_model_name,
            "index_path": str(self.index_path),
        }
        
        # Count by module and difficulty
        if self.metadata:
            modules = {}
            difficulties = {}
            for chunk in self.metadata:
                module = chunk.get("source", "unknown")
                modules[module] = modules.get(module, 0) + 1
                
                difficulty = chunk.get("difficulty", "unknown")
                difficulties[difficulty] = difficulties.get(difficulty, 0) + 1
            
            stats["chunks_by_module"] = modules
            stats["chunks_by_difficulty"] = difficulties
        
        return stats


# Global vector store instance
vector_store = VectorStore()


# CLI usage for building index
if __name__ == "__main__":
    from app.services.document_processor import DocumentProcessor
    
    print("=" * 60)
    print("Vector Store Builder - LearninGPT AI Coach")
    print("=" * 60)
    print()
    
    # Load processed chunks
    processor = DocumentProcessor()
    chunks = processor.load_processed_chunks()
    
    print(f"Loaded {len(chunks)} chunks from documents")
    print()
    
    # Build index
    print("Building FAISS index...")
    vector_store.build_index(chunks, force_rebuild=True)
    
    print()
    print("Index built successfully!")
    print()
    
    # Show statistics
    stats = vector_store.get_statistics()
    print("Statistics:")
    print(f"  Total vectors: {stats['total_vectors']}")
    print(f"  Embedding dimension: {stats['dimension']}")
    print(f"  Model: {stats['embedding_model']}")
    print()
    print("Chunks by module:")
    for module, count in stats.get('chunks_by_module', {}).items():
        print(f"  {module}: {count} chunks")
    print()
    
    # Test search
    print("Testing search...")
    test_query = "What is a Sprint Retrospective?"
    results = vector_store.search(test_query, top_k=3)
    
    print(f"\nTop 3 results for: '{test_query}'")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. Module: {result.get('source', 'unknown')}")
        print(f"   Relevance: {result.get('relevance', 0):.3f}")
        print(f"   Preview: {result.get('text', '')[:100]}...")
    
    print("\n✓ Vector store ready for use!")
