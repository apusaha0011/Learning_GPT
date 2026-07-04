"""
Test script for short answer extraction.
"""

import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from admin_question_generation.short_answer_extractor import short_answer_extractor


def test_short_answer_extraction():
    """Test short answer extraction from sample file."""
    
    print("=" * 80)
    print("SHORT ANSWER EXTRACTION TEST")
    print("=" * 80)
    
    # Test file
    test_file = Path(__file__).parent / "sample_short_answer.txt"
    
    print(f"\nReading test file: {test_file}")
    
    # Read the file
    with open(test_file, 'r', encoding='utf-8') as f:
        text = f.read()
    
    print(f"\nFile content ({len(text)} characters):")
    print("-" * 80)
    print(text[:300] + "..." if len(text) > 300 else text)
    print("-" * 80)
    
    # Extract questions
    questions = short_answer_extractor.extract_from_text(text)
    
    print(f"\n✅ Extracted {len(questions)} questions\n")
    
    # Display each question
    for i, q in enumerate(questions, 1):
        print(f"Question {i}:")
        print(f"  Q: {q['question']}")
        print(f"  A: {q['ans'][:100]}..." if len(q['ans']) > 100 else f"  A: {q['ans']}")
        print()
    
    # Save to JSON
    output_file = Path(__file__).parent / "extracted_short_answers.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(questions, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved extracted questions to: {output_file}")
    
    # Validation
    expected_count = 5
    if len(questions) == expected_count:
        print(f"\n✅ SUCCESS: Extracted {expected_count} questions as expected!")
    else:
        print(f"\n⚠️ WARNING: Expected {expected_count} questions, got {len(questions)}")
    
    return questions


if __name__ == "__main__":
    try:
        test_short_answer_extraction()
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
