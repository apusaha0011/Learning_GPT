"""
Test script for multi-choice question extractor.
Tests the extraction of questions with multiple correct answers.
"""

import sys
import os
import re
import io
from pathlib import Path
from typing import List, Dict, Any, Optional

# Standalone test - doesn't require app config


class TestMultiChoiceExtractor:
    """Standalone test version of MultiChoiceExtractor."""
    
    def preprocess_text(self, text: str) -> str:
        """Preprocess text to normalize format for parsing."""
        # Join multi-line answer arrays like "[2,\n4]" -> "[2, 4]"
        text = re.sub(r'\[\s*(\d+)\s*,\s*\n\s*(\d+)\s*\]', r'[\1, \2]', text)
        text = re.sub(r'\[\s*(\d+)\s*,\s*\n\s*(\d+)\s*,\s*\n\s*(\d+)\s*\]', r'[\1, \2, \3]', text)
        text = re.sub(r'\[\s*(\d+)\s*,\s*\n\s*(\d+)\s*,\s*\n\s*(\d+)\s*,\s*\n\s*(\d+)\s*\]', r'[\1, \2, \3, \4]', text)
        
        def fix_multiline_array(match):
            content = match.group(1)
            numbers = re.findall(r'\d+', content)
            if numbers:
                return '[' + ', '.join(numbers) + ']'
            return match.group(0)
        
        text = re.sub(r'\[([^\]]*)\]', fix_multiline_array, text, flags=re.DOTALL)
        return text
    
    def parse_options_inline(self, options_text: str) -> Dict[str, str]:
        """Parse options that are on a single line."""
        options = {}
        pattern = r'(\d+)\s*[\.\):\-]\s*([^0-9]+?)(?=\s*\d+\s*[\.\):\-]|$)'
        matches = re.findall(pattern, options_text.strip())
        
        for num, text in matches:
            options[num.strip()] = text.strip()
        
        if not options:
            parts = re.split(r'\s+(\d+)\s*[\.\):\-]\s*', options_text.strip())
            if len(parts) > 1:
                if parts[0].strip() and not parts[0].strip().isdigit():
                    options['1'] = parts[0].strip()
                for i in range(1, len(parts) - 1, 2):
                    if i + 1 < len(parts):
                        num = parts[i].strip()
                        text = parts[i + 1].strip()
                        if num and text:
                            options[num] = text
        
        return options
    
    def parse_answer_array(self, answer_text: str) -> List[int]:
        """Parse answer array like "[2, 4]" or "2, 4"."""
        cleaned = answer_text.strip()
        cleaned = re.sub(r'[\[\]\(\)]', '', cleaned)
        numbers = re.findall(r'\d+', cleaned)
        return [int(n) for n in numbers]
    
    def parse_question_block(self, block: str, q_num: str) -> Optional[Dict[str, Any]]:
        """Parse a single question block."""
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        
        if not lines:
            return None
        
        question_text = ""
        options = {}
        correct_answers = []
        
        state = "question"
        options_buffer = []
        answer_buffer = []
        
        for line in lines:
            line_lower = line.lower().strip()
            
            if line_lower.startswith('options:') or line_lower == 'options':
                state = "options"
                rest = line[line.lower().index('options') + 8:].strip() if 'options' in line.lower() else ""
                if rest:
                    options_buffer.append(rest)
                continue
            
            if line_lower.startswith('answer:') or line_lower == 'answer':
                state = "answer"
                rest = line[line.lower().index('answer') + 7:].strip() if 'answer' in line.lower() else ""
                if rest:
                    answer_buffer.append(rest)
                continue
            
            if state == "question":
                if question_text:
                    question_text += " " + line
                else:
                    question_text = line
            elif state == "options":
                options_buffer.append(line)
            elif state == "answer":
                answer_buffer.append(line)
        
        options_text = " ".join(options_buffer)
        if options_text:
            options = self.parse_options_inline(options_text)
        
        answer_text = " ".join(answer_buffer)
        if answer_text:
            correct_answers = self.parse_answer_array(answer_text)
        
        if not question_text or not options or not correct_answers:
            return None
        
        valid_option_nums = set(int(k) for k in options.keys())
        valid_answers = [a for a in correct_answers if a in valid_option_nums]
        
        if not valid_answers:
            return None
        
        return {
            "question": question_text.strip(),
            "options": options,
            "correct_answers": valid_answers
        }
    
    def extract_questions_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract multi-choice questions from document text."""
        questions = []
        
        text = self.preprocess_text(text)
        
        pattern = r'Q(\d+)\.\s*(.+?)(?=Q\d+\.|$)'
        matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
        
        print(f"Found {len(matches)} question blocks")
        
        for q_num, block in matches:
            try:
                question_data = self.parse_question_block(block, q_num)
                if question_data:
                    questions.append(question_data)
            except Exception as e:
                print(f"Failed to parse Q{q_num}: {str(e)}")
        
        return questions


def test_multichoice_extraction():
    """Test multi-choice question extraction from sample text."""
    
    extractor = TestMultiChoiceExtractor()
    
    print("=" * 60)
    print("Testing Multi-Choice Question Extractor")
    print("=" * 60)
    
    # Sample text that simulates PDF extraction with multi-line answers
    sample_text = """
Q1. What is your favorite color?
Options:
1. Red 2. Blue 3. Green 4. Yellow
Answer:
[2, 4]

Q2. Which city do you live in?
Options:
1. New York 2. Los Angeles 3. Chicago 4. San Francisco
Answer:
[1, 3]

Q3. What type of music do you enjoy?
Options:
1. Pop 2. Rock 3. Classical 4. Jazz
Answer:
[1, 2]

Q4. Do you prefer coffee or tea?
Options:
1. Coffee 2. Tea 3. Both 4. Neither
Answer:
[1, 3]

Q5. What is your favorite season?
Options:
1. Winter 2. Spring 3. Summer 4. Fall
Answer:
[3, 4]
"""
    
    print("\nSample text (simulating clean extraction):")
    print("-" * 40)
    print(sample_text[:500] + "...")
    print("-" * 40)
    
    # Test extraction
    questions = extractor.extract_questions_from_text(sample_text)
    
    print(f"\n✅ Extracted {len(questions)} questions from sample")
    
    for i, q in enumerate(questions, 1):
        print(f"\nQ{i}. {q['question']}")
        print(f"Options: {q['options']}")
        print(f"Correct: {q['correct_answers']}")
    
    # Test with multi-line answer format (simulating PDF extraction issues)
    print("\n" + "=" * 60)
    print("Testing with multi-line answer format (PDF extraction issue)")
    print("=" * 60)
    
    pdf_like_text = """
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
[1,
3]

Q3. What type of music do you enjoy?
Options:
1. Pop 2. Rock 3. Classical 4. Jazz
Answer:
[1,
2]
"""
    
    print("\nSample text (with multi-line answers like PDF extraction):")
    print("-" * 40)
    print(pdf_like_text[:400] + "...")
    print("-" * 40)
    
    # Test preprocessing
    preprocessed = extractor.preprocess_text(pdf_like_text)
    print("\nPreprocessed text (multi-line arrays fixed):")
    print("-" * 40)
    print(preprocessed[:400] + "...")
    print("-" * 40)
    
    # Test extraction
    questions2 = extractor.extract_questions_from_text(pdf_like_text)
    
    if questions2:
        print(f"\n✅ Extracted {len(questions2)} questions from PDF-like format")
        for i, q in enumerate(questions2, 1):
            print(f"\nQ{i}. {q['question']}")
            print(f"Options: {q['options']}")
            print(f"Correct: {q['correct_answers']}")
    else:
        print("\n❌ No questions extracted from PDF-like format")
    
    # Test edge cases
    print("\n" + "=" * 60)
    print("Testing edge cases")
    print("=" * 60)
    
    # Test options parsing
    print("\nTesting inline options parsing:")
    options_text = "1. Red 2. Blue 3. Green 4. Yellow"
    parsed_options = extractor.parse_options_inline(options_text)
    print(f"Input: '{options_text}'")
    print(f"Parsed: {parsed_options}")
    
    # Test answer parsing
    print("\nTesting answer array parsing:")
    test_answers = ["[2, 4]", "[1,3]", "2, 4", "[2,\n4]", "[1, 2, 3]"]
    for ans in test_answers:
        parsed = extractor.parse_answer_array(ans)
        print(f"  '{ans}' -> {parsed}")
    
    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)
    
    return len(questions) > 0 and len(questions2) > 0


if __name__ == "__main__":
    success = test_multichoice_extraction()
    sys.exit(0 if success else 1)
