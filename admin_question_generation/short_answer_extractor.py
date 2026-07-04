"""
Short Answer Quiz extractor from DOCX and PDF documents.
Extracts questions and text answers (not multiple choice).
"""

import re
import io
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
from docx import Document
from pypdf import PdfReader

from app.utils.logger import logger


class ShortAnswerExtractor:
    """Extract short answer quiz questions from documents."""
    
    def __init__(self):
        """Initialize short answer extractor."""
        pass
    
    def download_file(self, url: str) -> Optional[bytes]:
        """
        Download file from URL.
        
        Args:
            url: File URL
            
        Returns:
            File content as bytes or None if failed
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
            content: DOCX file content as bytes
            
        Returns:
            Extracted text
        """
        try:
            doc = Document(io.BytesIO(content))
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text
        except Exception as e:
            logger.error(f"Failed to extract text from DOCX: {str(e)}")
            return ""
    
    def extract_text_from_pdf(self, content: bytes) -> str:
        """
        Extract text from PDF file.
        
        Args:
            content: PDF file content as bytes
            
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
    
    def normalize_text(self, text: str) -> str:
        """
        Normalize text by removing extra whitespace and joining broken lines.
        
        Args:
            text: Raw text
            
        Returns:
            Normalized text
        """
        # Step 0: Join broken lines where a word is split across multiple lines
        # This handles cases where PDF extraction puts each word on its own line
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
                not re.match(r'^(?:Level|Answer|Explanation|Expl|Question|Q\d|\d+[\.\)]|Ans)', 
                                  lines[i + 1].strip(), re.IGNORECASE) and
                not re.match(r'^(?:Level|Answer|Explanation|Expl|Question|Q\d|\d+[\.\)]|Ans)', 
                                  line.strip(), re.IGNORECASE)):
                # Join with next line
                joined_lines.append(line + " " + lines[i + 1].strip())
                i += 2
            else:
                joined_lines.append(line)
                i += 1
        
        text = '\n'.join(joined_lines)
        
        # Step 1: Fix section headers with newlines
        text = re.sub(r'Answer\s*\n\s*:\s*', 'Answer: ', text, flags=re.IGNORECASE)
        text = re.sub(r'Explanation\s*\n\s*:\s*', 'Explanation: ', text, flags=re.IGNORECASE)
        text = re.sub(r'Explaination\s*\n\s*:\s*', 'Explaination: ', text, flags=re.IGNORECASE)
        text = re.sub(r'Level\s*\n\s*:\s*', 'Level: ', text, flags=re.IGNORECASE)
        
        # Step 2: Replace multiple spaces with single space (common in PDFs)
        text = re.sub(r'  +', ' ', text)
        # Normalize line breaks
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'\r', '\n', text)
        return text.strip()
    
    def extract_question_and_answer(self, block: str) -> Optional[Dict[str, str]]:
        """
        Extract question and answer from a text block.
        Handles multi-line questions and answers dynamically.
        Also handles inline answers (question and answer on same line).
        
        Supports formats:
        - Q1. What is your name?
          Ans. Your answer...
        - Q1. What is capital? Ans. Paris (inline answer)
        - Question 1) What is Scrum?
        - 1) What is agile?
        
        Args:
            block: Text block containing one question and answer
            
        Returns:
            Dict with question and ans, or None
        """
        # Normalize whitespace first
        block = self.normalize_text(block)
        
        # First, check if this is an inline format: Q1. Question? Ans. Answer
        inline_match = re.match(r'^(?:Question\s*)?[Qq]?(\d+)[\)\.\:]\s*(.+?)\s+(?:Answer|Ans|A)[\:\.\)]\s*(.+)$', block, re.IGNORECASE)
        if inline_match:
            question = inline_match.group(2).strip()
            answer = inline_match.group(3).strip()
            return {
                "question": question,
                "ans": answer
            }
        
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        question_lines = []
        answer_lines = []
        found_question_start = False
        found_answer_start = False
        explanation = ""  # Add explanation tracking
        found_explanation = False  # Track if we've started collecting explanation
        
        for i, line in enumerate(lines):
            # Check if this line has inline answer: Q1. Question? Ans. Answer
            inline_match = re.match(r'^(?:Question\s*)?[Qq]?(\d+)[\)\.\:]\s*(.+?)\s+(?:Answer|Ans|A)[\:\.\)]\s*(.+)$', line, re.IGNORECASE)
            if inline_match and not found_question_start:
                question = inline_match.group(2).strip()
                answer = inline_match.group(3).strip()
                return {
                    "question": question,
                    "ans": answer
                }
            
            # Check if this line starts a question
            # Matches: Question 1), Q1., 1), Q1), Question 1:, etc.
            q_start_match = re.match(r'^(?:Question\s*)?[Qq]?(\d+)[\)\.\:]\s*(.*)$', line, re.IGNORECASE)
            
            if q_start_match and not found_question_start:
                # This is the start of a question
                found_question_start = True
                question_text = q_start_match.group(2).strip()
                if question_text:  # Only add if there's text after the number
                    question_lines.append(question_text)
                continue
            
            # Check if this line starts an answer (Ans., Answer:, A:, etc.)
            a_start_match = re.match(r'^(?:Answer|Ans|A)[\:\.\)]\s*(.+?)$', line, re.IGNORECASE)
            
            if a_start_match and found_question_start and not found_answer_start:
                # This is the start of an answer
                found_answer_start = True
                answer_text = a_start_match.group(1).strip()
                if answer_text:  # Only add if there's text after the prefix
                    answer_lines.append(answer_text)
                continue
            
            # Check if this is another question starting (Q2., Q3., etc.) - stop processing
            if re.match(r'^(?:Question\s*)?[Qq]?(\d+)[\)\.\:]', line, re.IGNORECASE) and found_question_start:
                break
            
            # Check for "Explanation:" or "Explaination:" format (supports both spellings)
            explanation_match = re.match(r'^Expl[ai]+nation[\:\.\)]\s*(.+)$', line, re.IGNORECASE)
            if explanation_match:
                explanation = explanation_match.group(1).strip()
                found_explanation = True
                continue
            
            # If we've found explanation header, collect all subsequent lines until next section
            if found_explanation:
                # Stop collecting if we hit another section marker
                if re.match(r'^(?:Level|Question|Q\d|Answer|Ans)', line, re.IGNORECASE):
                    found_explanation = False
                else:
                    # Add this line to explanation
                    if explanation and line:
                        explanation += " " + line
                    elif line:
                        explanation = line
                    continue
            
            # If we found question start but not answer start yet, this is part of the question
            if found_question_start and not found_answer_start:
                # Check if line looks like answer start without prefix
                # (but not if it's just a continuation of question)
                if not re.match(r'^(?:Answer|Ans|A)[\:\.\)]', line, re.IGNORECASE):
                    question_lines.append(line)
            
            # If we found answer start, this is part of the answer
            elif found_answer_start:
                answer_lines.append(line)
        
        # If no explicit answer marker found, treat remaining lines as answer
        if found_question_start and not found_answer_start and len(lines) > 1:
            # Find where question ends (after first occurrence of ?)
            question_text = ' '.join(question_lines)
            if '?' in question_text:
                # Split at question mark
                parts = question_text.split('?', 1)
                question_lines = [parts[0] + '?']
                if len(parts) > 1 and parts[1].strip():
                    answer_lines = [parts[1].strip()]
            else:
                # No question mark, take first line as question, rest as answer
                if len(question_lines) > 1:
                    answer_lines = question_lines[1:]
                    question_lines = [question_lines[0]]
        
        # Join all lines
        question = ' '.join(question_lines).strip()
        answer = ' '.join(answer_lines).strip()
        
        # Validate we have both question and answer
        if not question or not answer:
            logger.warning(f"Failed to extract Q&A from block (Q:{bool(question)}, A:{bool(answer)}): {block[:150]}...")
            return None
        
        return {
            "question": question,
            "ans": answer,
            "explanation": explanation
        }
    
    def split_into_blocks(self, text: str) -> List[str]:
        """
        Split document text into individual question blocks.
        Supports multiple formats dynamically.
        Handles cases where questions may be on the same line (PDF issue).
        
        Args:
            text: Full document text
            
        Returns:
            List of text blocks, each containing one question
        """
        blocks = []
        
        # Normalize first (removes extra spaces from PDFs)
        text = self.normalize_text(text)
        
        # Strategy 1: Split by Q1., Q2., Q3. pattern
        # IMPORTANT: No \n requirement - splits even if on same line
        parts = re.split(r'(?=[Qq]\d+\.)', text)
        
        if len(parts) > 1:
            blocks = [p.strip() for p in parts if p.strip()]
            logger.info(f"Split by Q pattern: {len(blocks)} blocks")
            return blocks
        
        # Strategy 2: Split by Question N pattern
        parts = re.split(r'(?=Question\s+\d+)', text, flags=re.IGNORECASE)
        if len(parts) > 1:
            blocks = [p.strip() for p in parts if p.strip()]
            logger.info(f"Split by 'Question N' format: {len(blocks)} blocks")
            return blocks
        
        # Strategy 3: Split by any question pattern with markers
        # Matches: Question 1), 1), Q1), etc.
        pattern = r'(?=(?:Question\s*)?[Qq]?\d+[\)\:])'
        parts = re.split(pattern, text, flags=re.IGNORECASE)
        
        if len(parts) > 1:
            blocks = [p.strip() for p in parts if p.strip()]
            logger.info(f"Split by question pattern: {len(blocks)} blocks")
            return blocks
        
        # If no blocks found, treat entire text as one block
        if not blocks and text.strip():
            logger.info(f"Single block (no split): 1 block")
            blocks = [text.strip()]
        
        return blocks
    
    def extract_from_text(self, text: str) -> List[Dict[str, str]]:
        """
        Extract all short answer questions from text.
        
        Args:
            text: Document text
            
        Returns:
            List of question-answer dicts
        """
        if not text or not text.strip():
            return []
        
        # Split into blocks
        blocks = self.split_into_blocks(text)
        
        if not blocks:
            logger.warning("No question blocks found in document")
            return []
        
        # Parse each block
        questions = []
        for block in blocks:
            result = self.extract_question_and_answer(block)
            if result:
                questions.append(result)
        
        logger.info(f"Extracted {len(questions)} short answer questions from {len(blocks)} blocks")
        return questions
    
    def extract_from_files(self, file_paths: List[str]) -> tuple[List[Dict[str, str]], List[str]]:
        """
        Extract short answer questions from multiple files.
        
        Args:
            file_paths: List of file paths (URLs or local paths)
            
        Returns:
            Tuple of (questions list, errors list)
        """
        all_questions = []
        errors = []
        
        for file_path in file_paths:
            try:
                logger.info(f"Processing file: {file_path}")
                
                # Extract text
                text = self.extract_text_from_file(file_path)
                if not text:
                    error_msg = f"No text extracted from: {file_path}"
                    logger.warning(error_msg)
                    errors.append(error_msg)
                    continue
                
                # Extract questions
                questions = self.extract_from_text(text)
                if not questions:
                    error_msg = f"No questions found in: {file_path}"
                    logger.warning(error_msg)
                    errors.append(error_msg)
                    continue
                
                all_questions.extend(questions)
                logger.info(f"Extracted {len(questions)} questions from {file_path}")
                
            except Exception as e:
                error_msg = f"Error processing {file_path}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)
        
        return all_questions, errors


# Global instance
short_answer_extractor = ShortAnswerExtractor()
