"""
Quiz extractor from DOCX and PDF documents.
Extracts questions, options, and correct answers using pattern matching and AI.
"""

import re
import io
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
from docx import Document
from pypdf import PdfReader

from app.utils.logger import logger


class QuizExtractor:
    """Extract quiz questions from documents."""
    
    def __init__(self):
        """Initialize quiz extractor."""
        # Simplified and more precise patterns
        pass
    
    def normalize_pdf_text(self, text: str) -> str:
        """
        Normalize messy PDF text with excessive whitespace.
        
        Example input:
        "A)\n\nLondon\n\n\nB)\n\nBerlin"
        
        Output:
        "A) London\nB) Berlin"
        
        Args:
            text: Raw PDF text
            
        Returns:
            Normalized text
        """
        # Step 0: Join broken lines where a word is split across multiple lines
        # This handles cases where PDF extraction puts each word on its own line
        # But be careful not to join section headers with their content
        # Pattern: if line has 1-2 words and next line doesn't start with a marker, join them
        lines = text.split('\n')
        joined_lines = []
        i = 0
        while i < len(lines):
            line = lines[i]
            # Check if this is a short line (1-3 words) and next line exists
            # and doesn't start with a section marker
            if (i + 1 < len(lines) and 
                len(line.strip().split()) <= 3 and 
                line.strip() and 
                not re.match(r'^(?:Level|Question|Correct|Explanation|Expl|A\)|B\)|C\)|D\)|E\)|\d+[\.\)])', 
                                  lines[i + 1].strip(), re.IGNORECASE) and
                not re.match(r'^(?:Level|Question|Correct|Explanation|Expl|A\)|B\)|C\)|D\)|E\)|\d+[\.\)])', 
                                  line.strip(), re.IGNORECASE)):
                # Join with next line
                joined_lines.append(line + " " + lines[i + 1].strip())
                i += 2
            else:
                joined_lines.append(line)
                i += 1
        
        text = '\n'.join(joined_lines)
        
        # Step 1: Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Step 2: Fix "Correct\nAnswer:" pattern to be on one line
        text = re.sub(r'Correct\s*\n\s*Answer\s*:\s*', 'Correct Answer: ', text, flags=re.IGNORECASE)
        
        # Step 3: Join "Explanation\n:" into "Explanation:"
        text = re.sub(r'Explanation\s*\n\s*:\s*', 'Explanation: ', text, flags=re.IGNORECASE)
        text = re.sub(r'Explaination\s*\n\s*:\s*', 'Explaination: ', text, flags=re.IGNORECASE)
        
        # Step 4: Join "Level\n:" into "Level:"
        text = re.sub(r'Level\s*\n\s*:\s*', 'Level: ', text, flags=re.IGNORECASE)
        
        # Step 5: Remove spaces before/after option markers (A), B), C), etc.)
        # This will split options that are on same line like "C) Paris * D) Madrid"
        text = re.sub(r'\s*([A-E])\s*\)\s*', r'\n\1) ', text)
        
        # Step 6: Replace multiple newlines with single newline
        text = re.sub(r'\n+', '\n', text)
        
        # Step 7: Clean up asterisks (correct answer markers)
        # Make sure asterisk stays with its option
        text = re.sub(r'\s*\*\s*', ' *', text)
        
        # Step 8: Remove leading/trailing whitespace from each line
        lines = [line.strip() for line in text.split('\n')]
        text = '\n'.join(line for line in lines if line)
        
        return text
    
    def extract_question_and_options(self, block: str) -> Optional[Dict[str, Any]]:
        """
        Extract question, options, correct answer, and level from a quiz block.
        Uses line-by-line parsing for accuracy.
        
        Args:
            block: Text block containing one quiz question
            
        Returns:
            Parsed quiz dict or None
        """
        # Normalize messy PDF text first
        block = self.normalize_pdf_text(block)
        
        # Debug: log the block being parsed
        logger.info(f"Parsing block:\n{block[:300]}...")
        
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        question = None
        options = {}
        correct_answer = None
        level = "Beginner"  # Default level
        explanation = ""  # Default empty explanation
        found_explanation = False  # Track if we've started collecting explanation
        
        for i, line in enumerate(lines):
            # Normalize whitespace in each line too
            line = re.sub(r'\s+', ' ', line).strip()
            
            # Check if this is the question line (starts with number, Q1., Question 1, etc.)
            # Pattern 1: Q1., Question 1, etc.
            q_match = re.match(r'^(?:Q|Question)\s*\d+[\.:\)]\s*(.+?)$', line, re.IGNORECASE)
            if q_match:
                question_text = q_match.group(1).strip()
                # Remove any options that might be inline after the question
                question_text = re.split(r'\s+[A-E][\):\.]', question_text)[0].strip()
                question = question_text
                continue
            
            # Pattern 2: Plain number format "1. Question text"
            if not question:  # Only match if we haven't found question yet
                num_match = re.match(r'^\d+[\.\)]\s*(.+?)$', line)
                if num_match:
                    question_text = num_match.group(1).strip()
                    # Remove any options that might be inline
                    question_text = re.split(r'\s+[A-E][\):\.]', question_text)[0].strip()
                    # Make sure it's not an option (options have single letter before bracket)
                    if not re.match(r'^[A-E]\)', question_text):
                        question = question_text
                        continue
            
            # Check for "Correct Answer: X" format
            correct_match = re.match(r'^Correct\s+Answer:\s*([A-Ea-e])$', line, re.IGNORECASE)
            if correct_match:
                correct_answer = correct_match.group(1).lower()
                continue
            
            # Check for "Level: X" format
            level_match = re.match(r'^Level:\s*(Beginner|Intermediate|Advanced)$', line, re.IGNORECASE)
            if level_match:
                level = level_match.group(1).capitalize()
                found_explanation = False  # Reset when we hit Level
                continue
            
            # Check for "Explanation:" or "Explaination:" format (supports both spellings)
            explanation_match = re.match(r'^Expl[ai]+nation[\:\.\)]\s*(.+)$', line, re.IGNORECASE)
            if explanation_match:
                explanation = explanation_match.group(1).strip()
                found_explanation = True  # Start collecting explanation
                logger.info(f"Found explanation start: {explanation[:100]}...")
                continue
            
            # If we've found explanation header, collect all subsequent lines until next section
            if found_explanation:
                # Stop collecting if we hit another section marker
                if re.match(r'^(?:Level|Question|Q\d|Correct|Expl)', line, re.IGNORECASE):
                    logger.info(f"Stopping explanation collection at: {line}")
                    found_explanation = False
                else:
                    # Add this line to explanation
                    if explanation and line:
                        explanation += " " + line
                        logger.info(f"Appending to explanation: {line}")
                    elif line:
                        explanation = line
                    continue
            
            # Check if this is an option line (A), B), C), D), E))
            opt_match = re.match(r'^([A-E])\)\s*(.+?)(\s*\*\s*)?$', line, re.IGNORECASE)
            if opt_match:
                key = opt_match.group(1).lower()
                value = opt_match.group(2).strip()
                has_asterisk = opt_match.group(3) is not None
                
                # Check if asterisk is anywhere in the value
                if '*' in value:
                    has_asterisk = True
                    value = value.replace('*', '').strip()
                
                # Remove any trailing asterisk from the value
                value = re.sub(r'\s*\*\s*$', '', value).strip()
                
                options[key] = value
                
                # If this option has an asterisk, it's the correct answer
                if has_asterisk:
                    correct_answer = key
                
                continue
            
            # Alternative format: A: option or A. option
            opt_match2 = re.match(r'^([A-E])[:\.]\s*(.+?)(\s*\*\s*)?$', line, re.IGNORECASE)
            if opt_match2:
                key = opt_match2.group(1).lower()
                value = opt_match2.group(2).strip()
                has_asterisk = opt_match2.group(3) is not None
                
                # Check if asterisk is anywhere in the value
                if '*' in value:
                    has_asterisk = True
                    value = value.replace('*', '').strip()
                
                # Remove any trailing asterisk from the value
                value = re.sub(r'\s*\*\s*$', '', value).strip()
                
                options[key] = value
                
                if has_asterisk:
                    correct_answer = key
                
                continue
        
        # Validate we have minimum required data
        if not question or len(options) < 2:
            return None
        
        # If no correct answer found, default to 'a' (with warning)
        if not correct_answer:
            logger.warning(f"No correct answer found for: {question[:50]}...")
            correct_answer = list(options.keys())[0]  # Default to first option
        
        return {
            "question": question,
            "ans": options,
            "correct_ans": correct_answer,
            "level": level,
            "explanation": explanation
        }
    
    def download_file(self, url: str) -> Optional[bytes]:
        """
        Download file from URL.
        
        Args:
            url: File URL
            
        Returns:
            File content as bytes or None if error
        """
        try:
            logger.info(f"Downloading file from: {url}")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Failed to download file from {url}: {str(e)}")
            return None
    
    def extract_text_from_docx(self, content: bytes) -> str:
        """
        Extract text from DOCX file.
        
        Args:
            content: DOCX file content
            
        Returns:
            Extracted text
        """
        try:
            doc = Document(io.BytesIO(content))
            text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
            return text
        except Exception as e:
            logger.error(f"Failed to extract text from DOCX: {str(e)}")
            return ""
    
    def extract_text_from_pdf(self, content: bytes) -> str:
        """
        Extract text from PDF file.
        
        Args:
            content: PDF file content
            
        Returns:
            Extracted text
        """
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
        """
        Extract text from file (URL or local path).
        
        Args:
            file_path: URL or local file path
            
        Returns:
            Extracted text
        """
        # Check if it's a URL
        if file_path.startswith("http://") or file_path.startswith("https://"):
            content = self.download_file(file_path)
            if not content:
                return ""
            
            # Determine file type from URL
            if file_path.lower().endswith(".docx"):
                return self.extract_text_from_docx(content)
            elif file_path.lower().endswith(".pdf"):
                return self.extract_text_from_pdf(content)
            else:
                logger.warning(f"Unknown file type: {file_path}")
                return ""
        
        # Local file path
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
    
    def parse_quiz_block(self, block: str) -> Optional[Dict[str, Any]]:
        """
        Parse a single quiz question block using line-by-line parsing.
        
        Args:
            block: Text block containing one quiz question
            
        Returns:
            Parsed quiz question dict or None
        """
        # Use the new extraction method - it returns a dict or None
        result = self.extract_question_and_options(block)
        
        if not result:
            logger.warning(f"Failed to parse quiz block: {block[:100]}...")
            return None
        
        # The method already returns the properly formatted dict
        return result
    
    def split_into_quiz_blocks(self, text: str) -> List[str]:
        """
        Split document text into individual quiz question blocks.
        
        Args:
            text: Full document text
            
        Returns:
            List of text blocks, each containing one quiz question
        """
        blocks = []
        
        # First, normalize the text
        text = self.normalize_pdf_text(text)
        
        # Strategy 1: Split by Q1, Q2, Q3 format (most common)
        parts = re.split(r"\n(?=Q\d+\.)", text, flags=re.IGNORECASE)
        if len(parts) > 1:
            blocks = [p.strip() for p in parts if p.strip()]
            logger.info(f"Split by Q1, Q2 format: {len(blocks)} blocks")
        
        # Strategy 2: Split by "Question 1", "Question 2"
        if not blocks:
            parts = re.split(r"\n(?=Question\s+\d+)", text, flags=re.IGNORECASE)
            if len(parts) > 1:
                blocks = [p.strip() for p in parts if p.strip()]
                logger.info(f"Split by 'Question N' format: {len(blocks)} blocks")
        
        # Strategy 3: Split by question numbers (1., 2., 3.) - improved pattern
        if not blocks:
            # More aggressive pattern that handles "1.", "1)", "1 ."
            parts = re.split(r"\n(?=\d+[\.\)]\s+\w)", text)
            if len(parts) > 1:
                blocks = [p.strip() for p in parts if p.strip()]
                logger.info(f"Split by '1.' format: {len(blocks)} blocks")
        
        # Strategy 4: Split by double/triple newlines (fallback)
        if not blocks:
            blocks = re.split(r"\n{2,}", text)
            blocks = [b.strip() for b in blocks if b.strip() and len(b) > 20]
            logger.info(f"Split by newlines: {len(blocks)} blocks")
        
        return blocks
    
    def extract_quizzes_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract all quiz questions from document text.
        
        Args:
            text: Document text
            
        Returns:
            List of parsed quiz questions
        """
        quizzes = []
        
        # Split into blocks
        blocks = self.split_into_quiz_blocks(text)
        
        logger.info(f"Found {len(blocks)} potential quiz blocks")
        
        # Parse each block
        for i, block in enumerate(blocks, 1):
            quiz = self.parse_quiz_block(block)
            if quiz:
                quizzes.append(quiz)
                logger.debug(f"Extracted quiz {i}: {quiz['question'][:50]}...")
            else:
                logger.debug(f"Failed to parse block {i}")
        
        return quizzes
    
    def extract_quizzes_from_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """
        Extract quizzes from multiple files.
        
        Args:
            file_paths: List of file URLs or local paths
            
        Returns:
            Dictionary with quizzes, counts, and errors
        """
        all_quizzes = []
        errors = []
        files_processed = 0
        
        for file_path in file_paths:
            try:
                logger.info(f"Processing file: {file_path}")
                
                # Extract text
                text = self.extract_text_from_file(file_path)
                if not text:
                    errors.append(f"Failed to extract text from: {file_path}")
                    continue
                
                # Extract quizzes
                quizzes = self.extract_quizzes_from_text(text)
                
                if quizzes:
                    all_quizzes.extend(quizzes)
                    files_processed += 1
                    logger.info(f"Extracted {len(quizzes)} quizzes from {file_path}")
                else:
                    errors.append(f"No quizzes found in: {file_path}")
                
            except Exception as e:
                error_msg = f"Error processing {file_path}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        return {
            "quizzes": all_quizzes,
            "total_questions": len(all_quizzes),
            "files_processed": files_processed,
            "errors": errors
        }


# Global extractor instance
quiz_extractor = QuizExtractor()
