"""Test PDF format extraction."""
from extractor import QuizExtractor

# Simulate PDF extraction with double spaces
test_block = """Question  1.  What  is  the  capital  city  of  France?  A:  London
B:  Berlin
C:  Paris  *  D:  Madrid"""

print("Testing with PDF format (double spaces):")
print(test_block)
print("\n" + "="*60)

extractor = QuizExtractor()
result = extractor.extract_question_and_options(test_block)

if result:
    print("\n✅ SUCCESS!")
    print(f"\nQuestion: {result['question']}")
    print(f"\nOptions:")
    for key, val in result['ans'].items():
        marker = "✓" if key == result['correct_ans'] else " "
        print(f"  {marker} {key}) {val}")
    print(f"\nCorrect Answer: {result['correct_ans']}")
    print(f"\nAsterisks removed: {'*' not in str(result)}")
else:
    print("\n❌ FAILED - No result extracted")
