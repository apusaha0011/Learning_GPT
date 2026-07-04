"""
Multi-choice question extractor from DOCX and PDF documents.
Handles questions with MULTIPLE correct answers in format [2, 4].

Expected document format:
Q1. What is your favorite color?
Options:
1. Red 2. Blue 3. Green 4. Yellow
Answer:
[2,
4]

Q2. Which city do you live in?
Options:
1. New York 2. Los Angeles 3. Chicago 4. San Francisco
Answer:
[1, 3]
"""

import re
import io
from pathlib import Path
from typing import List, Dict, Any, Optional
import requests
from docx import Document
from pypdf import PdfReader
import logging

from app.utils.logger import logger


class MultiChoiceExtractor:
    """Extract multi-choice questions with multiple correct answers from documents."""
    
    def __init__(self):
        """Initialize multi-choice extractor."""
        pass
    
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
            response = requests.get(url, timeout=60)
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
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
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
                # Try PDF first, then DOCX
                text = self.extract_text_from_pdf(content)
                if not text:
                    text = self.extract_text_from_docx(content)
                return text
        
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
    
    def preprocess_text(self, text: str) -> str:
        """
        Preprocess text to normalize format for parsing.
        Handles PDF extraction issues like split lines and excessive whitespace.
        
        Args:
            text: Raw extracted text
            
        Returns:
            Preprocessed text
        """
        # Step 0: Join broken lines where a word is split across multiple lines
        # This handles cases where PDF extraction puts each word on its own line
        # But be careful not to join section headers with their content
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
                not re.match(r'^(?:Level|Options|Answer|Explanation|Expl|A\)|B\)|C\)|D\)|E\)|\d+[\.\)]|\[)', 
                                  lines[i + 1].strip(), re.IGNORECASE) and
                not re.match(r'^(?:Level|Options|Answer|Explanation|Expl|A\)|B\)|C\)|D\)|E\)|\d+[\.\)])', 
                                  line.strip(), re.IGNORECASE)):
                # Join with next line
                joined_lines.append(line + " " + lines[i + 1].strip())
                i += 2
            else:
                joined_lines.append(line)
                i += 1
        
        text = '\n'.join(joined_lines)
        
        # Step 1: Join multi-line answer arrays like "[2,\n4]" -> "[2, 4]"
        text = re.sub(r'\[\s*(\d+)\s*,\s*\n\s*(\d+)\s*\]', r'[\1, \2]', text)
        
        # Handle more than 2 answers split across lines
        text = re.sub(r'\[\s*(\d+)\s*,\s*\n\s*(\d+)\s*,\s*\n\s*(\d+)\s*\]', r'[\1, \2, \3]', text)
        text = re.sub(r'\[\s*(\d+)\s*,\s*\n\s*(\d+)\s*,\s*\n\s*(\d+)\s*,\s*\n\s*(\d+)\s*\]', r'[\1, \2, \3, \4]', text)
        
        # Step 2: Fix "Answer\n:" into "Answer:"
        text = re.sub(r'Answer\s*\n\s*:\s*', 'Answer: ', text, flags=re.IGNORECASE)
        
        # Step 3: Fix "Explanation\n:" into "Explanation:"
        text = re.sub(r'Explanation\s*\n\s*:\s*', 'Explanation: ', text, flags=re.IGNORECASE)
        text = re.sub(r'Explaination\s*\n\s*:\s*', 'Explaination: ', text, flags=re.IGNORECASE)
        
        # Step 4: Fix "Level\n:" into "Level:"
        text = re.sub(r'Level\s*\n\s*:\s*', 'Level: ', text, flags=re.IGNORECASE)
        
        # Step 5: Normalize excessive whitespace from PDFs
        # Replace multiple spaces with single space
        text = re.sub(r' {2,}', ' ', text)
        
        # Step 6: Fix "Options:" section that might have excessive newlines
        # "Options:\n\n1. Red\n\n2. Blue" -> "Options:\n1. Red\n2. Blue"
        text = re.sub(r'(Options:)\s*\n+', r'\1\n', text, flags=re.IGNORECASE)
        
        # Step 7: Fix option numbers with excessive spacing "1.  Red" -> "1. Red"
        text = re.sub(r'(\d+)\.\s{2,}', r'\1. ', text)
        
        # Step 8: Replace multiple consecutive newlines with max 2
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Also handle case where numbers are on separate lines without comma on same line
        # Pattern: "[2,\n4]" or "[\n2,\n4\n]"
        def fix_multiline_array(match):
            content = match.group(1)
            # Extract all numbers
            numbers = re.findall(r'\d+', content)
            if numbers:
                return '[' + ', '.join(numbers) + ']'
            return match.group(0)
        
        text = re.sub(r'\[([^\]]*)\]', fix_multiline_array, text, flags=re.DOTALL)
        
        return text
    
    def parse_options_inline(self, options_text: str) -> Dict[str, str]:
        """
        Parse options that are on a single line like:
        "1. Red 2. Blue 3. Green 4. Yellow"
        
        Args:
            options_text: Options text
            
        Returns:
            Dictionary of {option_number: option_text}
        """
        options = {}
        
        # Pattern: number followed by dot/paren, then text until next number or end
        # Matches: "1. Red", "2) Blue", "3: Green"
        pattern = r'(\d+)\s*[\.\):\-]\s*([^0-9]+?)(?=\s*\d+\s*[\.\):\-]|$)'
        matches = re.findall(pattern, options_text.strip())
        
        for num, text in matches:
            options[num.strip()] = text.strip()
        
        # Fallback: try splitting by numbered items
        if not options:
            # Try pattern like "Red 2. Blue 3. Green" (missing first number)
            parts = re.split(r'\s+(\d+)\s*[\.\):\-]\s*', options_text.strip())
            if len(parts) > 1:
                # First part might be option 1 text
                if parts[0].strip() and not parts[0].strip().isdigit():
                    options['1'] = parts[0].strip()
                # Process remaining parts in pairs (number, text)
                for i in range(1, len(parts) - 1, 2):
                    if i + 1 < len(parts):
                        num = parts[i].strip()
                        text = parts[i + 1].strip()
                        if num and text:
                            options[num] = text
        
        return options
    
    def parse_answer_array(self, answer_text: str) -> List[int]:
        """
        Parse answer array like "[2, 4]" or "2, 4" or "[2,4]".
        
        Args:
            answer_text: Answer text
            
        Returns:
            List of correct answer numbers
        """
        # Remove brackets and whitespace
        cleaned = answer_text.strip()
        cleaned = re.sub(r'[\[\]\(\)]', '', cleaned)
        
        # Extract all numbers
        numbers = re.findall(r'\d+', cleaned)
        
        return [int(n) for n in numbers]
    
    def extract_questions_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract multi-choice questions from document text.
        
        Supports formats:
        - Q1. Question text...
        - 1. Question text...
        
        Args:
            text: Document text
            
        Returns:
            List of parsed questions
        """
        questions = []
        
        # Preprocess text to fix multi-line arrays
        text = self.preprocess_text(text)
        
        # Try pattern 1: Q1., Q2., etc.
        pattern1 = r'Q(\d+)\.\s*(.+?)(?=Q\d+\.|$)'
        matches1 = re.findall(pattern1, text, re.DOTALL | re.IGNORECASE)
        
        # Try pattern 2: Split by looking for the full question pattern
        # Each question starts with: [number]. [question text] Options: ... Answer: ... Level: ...
        # Split at boundaries where we see number at start of line followed eventually by "Options:"
        # Better approach: Use a regex that specifically looks for the question structure
        
        # Find all complete question blocks by matching the full structure
        # Pattern: number + dot + text + Options: + text + Answer: + text + (Level: optional)
        pattern2_full = r'(\d+)\.\s+(.+?)Options:\s*(.+?)Answer:\s*(.+?)(?=\d+\.\s+.+?Options:|$)'
        matches2_full = re.findall(pattern2_full, text, re.DOTALL | re.IGNORECASE)
        
        logger.info(f"Pattern matching found {len(matches2_full)} complete question structures")
        
        matches2 = []
        for match in matches2_full:
            q_num = match[0]
            # Reconstruct the full content (question + Options: + options + Answer: + answer + level if present)
            question_part = match[1].strip()
            options_part = match[2].strip()
            answer_part = match[3].strip()
            
            # Reconstruct block
            content = f"{question_part}\n\nOptions:\n{options_part}\n\nAnswer:\n{answer_part}"
            matches2.append((q_num, content))
        
        # Use whichever pattern found more matches
        if len(matches1) > len(matches2):
            matches = matches1
            logger.info(f"Found {len(matches)} question blocks (Q1. format)")
        else:
            matches = matches2
            logger.info(f"Found {len(matches)} question blocks (1. format with Options:)")
        
        for q_num, block in matches:
            try:
                question_data = self.parse_question_block(block, q_num)
                if question_data:
                    questions.append(question_data)
                    logger.debug(f"Extracted Q{q_num}: {question_data['question'][:50]}...")
            except Exception as e:
                logger.warning(f"Failed to parse Q{q_num}: {str(e)}")
        
        return questions
    
    def parse_question_block(self, block: str, q_num: str) -> Optional[Dict[str, Any]]:
        """
        Parse a single question block.
        
        Expected format:
        What is your favorite color?
        Options:
        1. Red 2. Blue 3. Green 4. Yellow
        Answer:
        [2, 4]
        Level: Beginner
        
        Args:
            block: Question block text
            q_num: Question number
            
        Returns:
            Parsed question dict or None
        """
        # Debug: log the block being parsed
        logger.info(f"Parsing Q{q_num} block:\n{block[:200]}...")
        
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        question_text = ""
        options = {}
        correct_answers = []
        level = "Beginner"  # Default level
        explanation = ""  # Default empty explanation
        found_explanation = False  # Track if we've started collecting explanation
        
        # State machine for parsing
        state = "question"  # question, options, answer, level, explanation
        options_buffer = []
        answer_buffer = []
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Check for section markers
            if line_lower.startswith('options:') or line_lower == 'options':
                state = "options"
                # Check if options are on same line
                rest = line[line.lower().index('options') + 8:].strip() if 'options' in line.lower() else ""
                if rest:
                    options_buffer.append(rest)
                continue
            
            if line_lower.startswith('answer:') or line_lower == 'answer':
                state = "answer"
                # Check if answer is on same line
                rest = line[line.lower().index('answer') + 7:].strip() if 'answer' in line.lower() else ""
                if rest:
                    answer_buffer.append(rest)
                continue
            
            if line_lower.startswith('level:'):
                # Extract level value
                level_text = line[line.lower().index('level:') + 6:].strip()
                if level_text in ['Beginner', 'Intermediate', 'Advanced']:
                    level = level_text
                state = "level"
                continue
            
            # Check for "Explanation:" or "Explaination:" format (supports both spellings)
            if re.match(r'^expl[ai]+nation[\:\.\)]', line_lower):
                state = "explanation"
                # Extract explanation value
                expl_match = re.match(r'^expl[ai]+nation[\:\.\)]\s*(.+)$', line_lower)
                if expl_match:
                    explanation = line[line.lower().index(line_lower.split(':')[0]) + len(line_lower.split(':')[0]):].strip()
                    # Remove leading colon or other separator if present
                    explanation = re.sub(r'^[\:\.\)]\s*', '', explanation)
                found_explanation = True
                continue
            
            # Collect content based on state
            if state == "question":
                if question_text:
                    question_text += " " + line
                else:
                    question_text = line
            elif state == "options":
                # Check if this line is an option (starts with number)
                if re.match(r'^\d+[\.\)]\s+', line):
                    options_buffer.append(line)
                else:
                    # Might be continuation of previous option or just text
                    options_buffer.append(line)
            elif state == "answer":
                answer_buffer.append(line)
            elif state == "explanation":
                # Collect explanation content
                if line and not re.match(r'^(?:Level|Question|Expl)', line_lower):
                    if explanation:
                        explanation += " " + line
                    else:
                        explanation = line
                else:
                    # Hit another section, stop collecting explanation
                    if re.match(r'^Level:', line_lower):
                        state = "level"
                        level_text = line[line.lower().index('level:') + 6:].strip()
                        if level_text in ['Beginner', 'Intermediate', 'Advanced']:
                            level = level_text
                    found_explanation = False
        
        # Parse collected options
        if options_buffer:
            # Debug log
            logger.info(f"Q{q_num} options_buffer: {options_buffer}")
            
            # Check if options are inline (multiple numbers on same line) or separate lines
            # If we see "1. Red 2. Blue" on one line, use inline parser
            # If we see just "1. Red" on one line, use line-by-line parser
            
            # Detect if it's inline format by checking if first line has multiple option numbers
            first_line = options_buffer[0] if options_buffer else ""
            option_numbers_in_first_line = re.findall(r'\d+\s*[\.\):]', first_line)
            
            if len(option_numbers_in_first_line) > 1:
                # Inline format: "1. Red 2. Blue 3. Green"
                logger.info(f"Q{q_num} detected inline options format")
                options_text = " ".join(options_buffer)
                options = self.parse_options_inline(options_text)
            else:
                # Separate lines format: each option on its own line
                logger.info(f"Q{q_num} detected line-by-line options format")
                for line in options_buffer:
                    # Try to extract "1. Text" or "1) Text" pattern
                    match = re.match(r'^(\d+)[\.\)]\s+(.+)$', line.strip())
                    if match:
                        num = match.group(1)
                        text = match.group(2).strip()
                        options[num] = text
                
                # If line-by-line didn't work, try inline parsing as fallback
                if not options:
                    options_text = " ".join(options_buffer)
                    options = self.parse_options_inline(options_text)
        
        # Parse collected answers
        answer_text = " ".join(answer_buffer)
        if answer_text:
            correct_answers = self.parse_answer_array(answer_text)
        
        # Debug log results
        logger.info(f"Q{q_num} parsed - Question: {question_text[:50]}... Options: {len(options)} Answers: {correct_answers}")
        
        # Validate
        if not question_text:
            logger.warning(f"No question text found in Q{q_num}")
            return None
        
        if not options:
            logger.warning(f"No options found in Q{q_num}")
            return None
        
        if not correct_answers:
            logger.warning(f"Could not parse answer format in Q{q_num}")
            return None
        
        # Validate that correct answers reference valid options
        valid_option_nums = set(int(k) for k in options.keys())
        valid_answers = [a for a in correct_answers if a in valid_option_nums]
        
        if not valid_answers:
            logger.warning(f"No valid correct answers in Q{q_num}")
            return None
        
        return {
            "question": question_text.strip(),
            "options": options,
            "correct_answers": valid_answers,
            "level": level,
            "explanation": explanation
        }
    
    def extract_from_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """
        Extract multi-choice questions from multiple files.
        
        Args:
            file_paths: List of file URLs or local paths
            
        Returns:
            Dictionary with questions, counts, and errors
        """
        all_questions = []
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
                
                logger.info(f"Extracted text (first 500 chars): {text[:500]}")
                
                # Extract questions
                questions = self.extract_questions_from_text(text)
                
                if questions:
                    all_questions.extend(questions)
                    files_processed += 1
                    logger.info(f"Extracted {len(questions)} multi-choice questions from {file_path}")
                else:
                    errors.append(f"No multi-choice questions found in: {file_path}")
                
            except Exception as e:
                error_msg = f"Error processing {file_path}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)
        
        return {
            "questions": all_questions,
            "total_questions": len(all_questions),
            "files_processed": files_processed,
            "errors": errors
        }


# Global extractor instance
multichoice_extractor = MultiChoiceExtractor()
