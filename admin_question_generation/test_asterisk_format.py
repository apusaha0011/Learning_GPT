"""
Test script for quiz extraction with asterisk format.
Tests the new robust extractor with Q1, Q2 format and * markers.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from admin_question_generation.extractor import quiz_extractor
import json


def test_asterisk_format():
    """Test extraction from text file with asterisk markers."""
    
    print("=" * 70)
    print("Quiz Extraction Test - Asterisk Format (Q1, Q2, ...)")
    print("=" * 70)
    print()
    
    # Read the sample file
    sample_file = "sample_quiz_asterisk.txt"
    
    if not os.path.exists(sample_file):
        print(f"❌ Sample file not found: {sample_file}")
        print("Please run this from the admin_question_generation folder")
        return
    
    with open(sample_file, 'r', encoding='utf-8') as f:
        text = f.read()
    
    print(f"📄 Sample text (first 300 chars):")
    print("-" * 70)
    print(text[:300])
    print("...\n")
    
    # Extract quizzes
    print("🔍 Extracting quizzes...")
    quizzes = quiz_extractor.extract_quizzes_from_text(text)
    
    print(f"✅ Extracted {len(quizzes)} questions\n")
    
    # Display results
    if quizzes:
        print("=" * 70)
        print("Extracted Quizzes:")
        print("=" * 70)
        print()
        
        for i, quiz in enumerate(quizzes, 1):
            print(f"Question {i}: {quiz['question']}")
            print()
            for key, value in sorted(quiz['ans'].items()):
                marker = "✓" if key == quiz['correct_ans'] else " "
                print(f"  {marker} {key.upper()}) {value}")
            print(f"\n  Correct Answer: {quiz['correct_ans'].upper()}")
            print()
            print("-" * 70)
            print()
        
        # Verify all 10 questions
        print(f"📊 Summary:")
        print(f"  - Expected: 10 questions")
        print(f"  - Extracted: {len(quizzes)} questions")
        print(f"  - Success Rate: {len(quizzes)/10*100:.0f}%")
        print()
        
        # Verify correct answers
        expected_answers = ['c', 'b', 'b', 'b', 'c', 'c', 'c', 'b', 'c', 'd']
        correct_count = 0
        for i, quiz in enumerate(quizzes):
            if i < len(expected_answers) and quiz['correct_ans'] == expected_answers[i]:
                correct_count += 1
        
        print(f"  - Correct answers detected: {correct_count}/{min(len(quizzes), 10)}")
        print()
        
        # Save to JSON
        output_file = "test_output_asterisk.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(quizzes, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Results saved to: {output_file}")
        print()
        
        # Show JSON format (first question)
        print("📋 API Response Format (first question):")
        print("-" * 70)
        print(json.dumps([quizzes[0]], indent=2, ensure_ascii=False))
        print()
        
    else:
        print("❌ No quizzes extracted!")
        print()
    
    print("=" * 70)
    print("Test Complete!")
    print("=" * 70)


def test_reference_files():
    """Test extraction from existing REFERENCE QUESTIONS files."""
    print("\n\n")
    print("=" * 70)
    print("Testing with REFERENCE QUESTIONS files")
    print("=" * 70)
    print()
    
    test_files = [
        "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx",
    ]
    
    for file_path in test_files:
        if not os.path.exists(file_path):
            print(f"⚠️  File not found: {file_path}")
            continue
        
        print(f"📄 Processing: {os.path.basename(file_path)}")
        result = quiz_extractor.extract_quizzes_from_files([file_path])
        
        print(f"   ✅ Extracted {result['total_questions']} questions")
        if result['errors']:
            print(f"   ⚠️  Errors: {result['errors']}")
        print()


if __name__ == "__main__":
    # Test asterisk format
    test_asterisk_format()
    
    # Test reference files
    test_reference_files()
