"""
Test script for Learning GPT Chatbot.

Usage:
    python test_learning_gpt.py
"""

import requests
import json

# API base URL
BASE_URL = "http://localhost:8000/api/v1"

def test_learning_gpt_info():
    """Test the info endpoint."""
    print("\n" + "="*60)
    print("TEST 1: Learning GPT Info")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/learning-gpt/info")
    print(f"Status: {response.status_code}")
    print(f"Response:\n{json.dumps(response.json(), indent=2)}")
    return response.status_code == 200


def test_simple_greeting():
    """Test simple greeting."""
    print("\n" + "="*60)
    print("TEST 2: Simple Greeting")
    print("="*60)
    
    payload = {
        "user_message": "Hi",
        "conversation_history": []
    }
    
    print(f"Request:\n{json.dumps(payload, indent=2)}")
    
    response = requests.post(
        f"{BASE_URL}/learning-gpt/chat",
        json=payload
    )
    
    print(f"\nStatus: {response.status_code}")
    result = response.json()
    print(f"Response: {result['response'][:200]}...")
    print(f"Tokens used: {result.get('tokens_used')}")
    
    return response.status_code == 200, result.get("conversation_history", [])


def test_learning_question(conversation_history):
    """Test a learning question with context."""
    print("\n" + "="*60)
    print("TEST 3: Learning Question with Context")
    print("="*60)
    
    payload = {
        "user_message": "What is machine learning?",
        "conversation_history": conversation_history
    }
    
    print(f"Request:\n{json.dumps(payload, indent=2)}")
    
    response = requests.post(
        f"{BASE_URL}/learning-gpt/chat",
        json=payload
    )
    
    print(f"\nStatus: {response.status_code}")
    result = response.json()
    print(f"Response: {result['response'][:300]}...")
    print(f"Tokens used: {result.get('tokens_used')}")
    print(f"Conversation history length: {len(result.get('conversation_history', []))}")
    
    return response.status_code == 200, result.get("conversation_history", [])


def test_followup_question(conversation_history):
    """Test a follow-up question."""
    print("\n" + "="*60)
    print("TEST 4: Follow-up Question")
    print("="*60)
    
    payload = {
        "user_message": "Can you give me an example?",
        "conversation_history": conversation_history
    }
    
    print(f"Request: Follow-up with {len(conversation_history)} previous messages")
    
    response = requests.post(
        f"{BASE_URL}/learning-gpt/chat",
        json=payload
    )
    
    print(f"\nStatus: {response.status_code}")
    result = response.json()
    print(f"Response: {result['response'][:300]}...")
    print(f"Tokens used: {result.get('tokens_used')}")
    
    return response.status_code == 200


def test_complex_topic():
    """Test explanation of a complex topic."""
    print("\n" + "="*60)
    print("TEST 5: Complex Topic Explanation")
    print("="*60)
    
    payload = {
        "user_message": "Explain quantum computing in simple terms",
        "conversation_history": []
    }
    
    response = requests.post(
        f"{BASE_URL}/learning-gpt/chat",
        json=payload
    )
    
    print(f"\nStatus: {response.status_code}")
    result = response.json()
    print(f"Response: {result['response'][:400]}...")
    print(f"Tokens used: {result.get('tokens_used')}")
    
    return response.status_code == 200


def main():
    """Run all tests."""
    print("\n" + "🤖 " + "="*58)
    print("🤖 LEARNING GPT CHATBOT TEST SUITE")
    print("🤖 " + "="*58)
    
    try:
        # Test 1: Info endpoint
        test1_pass = test_learning_gpt_info()
        
        # Test 2: Simple greeting
        test2_pass, history = test_simple_greeting()
        
        # Test 3: Learning question with context
        test3_pass, history = test_learning_question(history)
        
        # Test 4: Follow-up question
        test4_pass = test_followup_question(history)
        
        # Test 5: Complex topic
        test5_pass = test_complex_topic()
        
        # Summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"✅ Info endpoint: {'PASS' if test1_pass else 'FAIL'}")
        print(f"✅ Simple greeting: {'PASS' if test2_pass else 'FAIL'}")
        print(f"✅ Learning question: {'PASS' if test3_pass else 'FAIL'}")
        print(f"✅ Follow-up question: {'PASS' if test4_pass else 'FAIL'}")
        print(f"✅ Complex topic: {'PASS' if test5_pass else 'FAIL'}")
        
        all_pass = all([test1_pass, test2_pass, test3_pass, test4_pass, test5_pass])
        print(f"\n{'🎉 ALL TESTS PASSED!' if all_pass else '❌ SOME TESTS FAILED'}")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to API")
        print("Make sure the server is running: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")


if __name__ == "__main__":
    main()
