"""
Test script for quiz extraction from local files.
Run this to verify quiz extraction works with your REFERENCE QUESTIONS files.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from admin_question_generation.extractor import quiz_extractor
import json


def test_local_extraction():
    """Test extraction from local REFERENCE QUESTIONS files."""
    
    print("=" * 60)
    print("Quiz Extraction Test")
    print("=" * 60)
    print()
    
    # Test files from REFERENCE QUESTIONS AND MATERIALS
    test_files = [
        "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx",
        "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_2.docx",
        "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_3.docx",
    ]
    
    print(f"Testing extraction from {len(test_files)} files...")
    print()
    
    # Extract quizzes
    result = quiz_extractor.extract_quizzes_from_files(test_files)
    
    # Print results
    print(f"✓ Files processed: {result['files_processed']}/{len(test_files)}")
    print(f"✓ Total questions extracted: {result['total_questions']}")
    print()
    
    if result['errors']:
        print("⚠ Errors:")
        for error in result['errors']:
            print(f"  - {error}")
        print()
    
    if result['quizzes']:
        print("Sample questions:")
        print()
        for i, quiz in enumerate(result['quizzes'][:3], 1):
            print(f"{i}. {quiz['question']}")
            for key, value in quiz['ans'].items():
                marker = "✓" if key == quiz['correct_ans'] else " "
                print(f"   {marker} {key}) {value}")
            print()
        
        # Save to JSON file
        output_file = "extracted_quizzes.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result['quizzes'], f, indent=2, ensure_ascii=False)
        
        print(f"✓ Full results saved to: {output_file}")
        print()
    else:
        print("✗ No quizzes extracted")
        print()
    
    print("=" * 60)
    print("Test complete!")
    print("=" * 60)


if __name__ == "__main__":
    test_local_extraction()
