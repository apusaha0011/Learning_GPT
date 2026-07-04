"""
Document Processor Service
Extracts text from DOCX files, chunks them, and prepares for vector storage.
"""

import os
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.config import settings, MODULE_FILES, MODULE_METADATA

# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Process DOCX documents into chunks for RAG system."""
    
    def __init__(self):
        """Initialize document processor."""
        self.reference_path = Path(settings.reference_docs_path)
        self.processed_path = Path(settings.processed_docs_path)
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
        
        # Ensure directories exist
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
    def extract_text_from_docx(self, file_path: Path) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text from a DOCX file.
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Tuple of (extracted_text, metadata)
        """
        logger.info(f"Extracting text from {file_path.name}")
        
        try:
            doc = Document(file_path)
            text_parts = []
            
            # Extract from paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text.strip())
            
            # Extract from tables
            for table in doc.tables:
                table_text = self._extract_table_text(table)
                if table_text:
                    text_parts.append(table_text)
            
            full_text = "\n\n".join(text_parts)
            
            # Get metadata
            metadata = self._extract_metadata(file_path, doc)
            
            logger.info(f"Extracted {len(full_text)} characters from {file_path.name}")
            return full_text, metadata
            
        except Exception as e:
            logger.error(f"Error extracting text from {file_path.name}: {str(e)}")
            raise
    
    def _extract_table_text(self, table: Table) -> str:
        """Extract text from a table."""
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):  # Only add non-empty rows
                rows.append(" | ".join(cells))
        return "\n".join(rows)
    
    def _extract_metadata(self, file_path: Path, doc: Document) -> Dict[str, Any]:
        """Extract metadata from document."""
        filename = file_path.name
        
        # Get predefined metadata or create default
        metadata = MODULE_METADATA.get(filename, {
            "module_number": 0,
            "title": filename.replace(".docx", ""),
            "topics": [],
            "difficulty": "intermediate"
        })
        
        # Add file-specific metadata
        metadata.update({
            "source": filename,
            "file_path": str(file_path),
            "paragraph_count": len(doc.paragraphs),
            "table_count": len(doc.tables)
        })
        
        return metadata
    
    def chunk_text(self, text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Split text into chunks with overlap.
        
        Args:
            text: Full text to chunk
            metadata: Document metadata
            
        Returns:
            List of chunks with metadata
        """
        logger.info(f"Chunking text from {metadata.get('source', 'unknown')}")
        
        chunks = []
        start = 0
        chunk_id = 0
        text_length = len(text)
        max_iterations = (text_length // (self.chunk_size - self.chunk_overlap)) + 10
        iteration = 0
        
        if text_length == 0:
            logger.warning(f"Empty text for {metadata.get('source', 'unknown')}")
            return chunks
        
        while start < text_length:
            iteration += 1
            if iteration > max_iterations:
                logger.error(f"Infinite loop detected in chunking for {metadata.get('source', 'unknown')}")
                break
            # Calculate end position
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < text_length:
                # Look for period, question mark, or exclamation
                boundaries = [
                    text.rfind('. ', start, end),
                    text.rfind('? ', start, end),
                    text.rfind('! ', start, end),
                    text.rfind('\n\n', start, end)
                ]
                # Filter out -1 (not found) values
                valid_boundaries = [b for b in boundaries if b > start]
                
                if valid_boundaries:
                    sentence_end = max(valid_boundaries)
                    end = sentence_end + 1
            
            # Extract chunk
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunk = {
                    "text": chunk_text,
                    "chunk_id": chunk_id,
                    "start_char": start,
                    "end_char": end,
                    **metadata  # Include all document metadata
                }
                chunks.append(chunk)
                chunk_id += 1
            
            # Move to next chunk with overlap
            if end >= text_length:
                break  # We've reached the end
            
            # Ensure we always move forward
            new_start = end - self.chunk_overlap
            if new_start <= start:
                # Prevent infinite loop - always advance at least 1 character
                start = start + 1
            else:
                start = new_start
        
        logger.info(f"Created {len(chunks)} chunks from {metadata.get('source', 'unknown')}")
        return chunks
    
    def process_document(self, filename: str) -> List[Dict[str, Any]]:
        """
        Process a single document: extract text and chunk it.
        
        Args:
            filename: Name of DOCX file
            
        Returns:
            List of chunks with metadata
        """
        file_path = self.reference_path / filename
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Extract text
        text, metadata = self.extract_text_from_docx(file_path)
        
        # Chunk text
        chunks = self.chunk_text(text, metadata)
        
        # Save processed chunks
        self._save_chunks(filename, chunks)
        
        return chunks
    
    def process_all_documents(self) -> List[Dict[str, Any]]:
        """
        Process all module documents.
        
        Returns:
            Combined list of all chunks
        """
        logger.info("Processing all module documents")
        all_chunks = []
        
        for filename in MODULE_FILES:
            try:
                chunks = self.process_document(filename)
                all_chunks.extend(chunks)
            except Exception as e:
                logger.error(f"Failed to process {filename}: {str(e)}")
                continue
        
        logger.info(f"Total chunks created: {len(all_chunks)}")
        
        # Save combined chunks
        self._save_all_chunks(all_chunks)
        
        return all_chunks
    
    def _save_chunks(self, filename: str, chunks: List[Dict[str, Any]]):
        """Save chunks for a specific document."""
        output_filename = filename.replace(".docx", "_chunks.json")
        output_path = self.processed_path / output_filename
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(chunks)} chunks to {output_path}")
    
    def _save_all_chunks(self, chunks: List[Dict[str, Any]]):
        """Save all combined chunks."""
        output_path = self.processed_path / "all_chunks.json"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(chunks)} combined chunks to {output_path}")
    
    def load_processed_chunks(self) -> List[Dict[str, Any]]:
        """Load previously processed chunks."""
        chunks_file = self.processed_path / "all_chunks.json"
        
        if not chunks_file.exists():
            logger.warning("No processed chunks found. Processing documents...")
            return self.process_all_documents()
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            chunks = json.load(f)
        
        logger.info(f"Loaded {len(chunks)} chunks from {chunks_file}")
        return chunks
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about processed documents."""
        chunks = self.load_processed_chunks()
        
        stats = {
            "total_chunks": len(chunks),
            "total_documents": len(set(chunk.get("source") for chunk in chunks)),
            "chunks_by_module": {},
            "chunks_by_difficulty": {},
            "total_characters": sum(len(chunk.get("text", "")) for chunk in chunks)
        }
        
        for chunk in chunks:
            # Count by source
            source = chunk.get("source", "unknown")
            stats["chunks_by_module"][source] = stats["chunks_by_module"].get(source, 0) + 1
            
            # Count by difficulty
            difficulty = chunk.get("difficulty", "unknown")
            stats["chunks_by_difficulty"][difficulty] = stats["chunks_by_difficulty"].get(difficulty, 0) + 1
        
        return stats


# CLI usage
if __name__ == "__main__":
    processor = DocumentProcessor()
    
    print("=" * 60)
    print("Document Processor - LearninGPT AI Coach")
    print("=" * 60)
    print()
    
    # Process all documents
    chunks = processor.process_all_documents()
    
    print()
    print("Processing complete!")
    print()
    
    # Display statistics
    stats = processor.get_statistics()
    print("Statistics:")
    print(f"  Total documents: {stats['total_documents']}")
    print(f"  Total chunks: {stats['total_chunks']}")
    print(f"  Total characters: {stats['total_characters']:,}")
    print()
    print("Chunks by module:")
    for module, count in stats['chunks_by_module'].items():
        print(f"  {module}: {count} chunks")
    print()
    print("Chunks by difficulty:")
    for difficulty, count in stats['chunks_by_difficulty'].items():
        print(f"  {difficulty}: {count} chunks")
    print()
    print("✓ Chunks saved to:", processor.processed_path / "all_chunks.json")
