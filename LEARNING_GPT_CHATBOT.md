# 🤖 Learning GPT Chatbot

## Overview

**Learning GPT** is a simple, friendly ChatGPT-based learning assistant built into the Roumsi AI platform. Unlike the main RAG-based chat system, Learning GPT provides pure conversational AI without document retrieval - perfect for general learning questions, homework help, and concept explanations.

## Key Features

✨ **Pure ChatGPT** - No RAG, no documents, just conversational AI  
🧠 **General Knowledge** - Powered by GPT-4o-mini for fast, accurate responses  
💭 **Context Aware** - Maintains conversation history for natural dialogue  
📚 **Educational Focus** - Designed specifically for learning and explanations  
🎯 **Simple API** - Easy to integrate with just one endpoint  

## API Endpoints

### 1. Chat with Learning GPT

**POST** `/api/v1/learning-gpt/chat`

Send a message and get a helpful learning response.

#### Request Body

```json
{
  "user_message": "Hi, can you help me learn about Python?",
  "conversation_history": []
}
```

**Fields:**
- `user_message` (string, required): Your message/question (1-2000 characters)
- `conversation_history` (array, optional): Previous conversation for context

#### Response

```json
{
  "response": "Hello! I'd be happy to help you learn about Python programming! Python is a versatile, beginner-friendly programming language...",
  "conversation_history": [
    {
      "role": "user",
      "content": "Hi, can you help me learn about Python?"
    },
    {
      "role": "assistant",
      "content": "Hello! I'd be happy to help you learn about Python programming!..."
    }
  ],
  "tokens_used": 245
}
```

### 2. Get Learning GPT Info

**GET** `/api/v1/learning-gpt/info`

Get information about Learning GPT capabilities.

#### Response

```json
{
  "name": "Learning GPT",
  "version": "1.0.0",
  "description": "A friendly AI learning assistant powered by ChatGPT",
  "capabilities": [
    "General knowledge Q&A",
    "Concept explanations",
    "Learning support",
    "Conversational context"
  ],
  "model": "gpt-4o-mini",
  "endpoint": "/api/v1/learning-gpt/chat"
}
```

## Usage Examples

### Example 1: Simple Greeting

```bash
curl -X POST "http://localhost:8000/api/v1/learning-gpt/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "Hi"
  }'
```

### Example 2: Learning Question

```bash
curl -X POST "http://localhost:8000/api/v1/learning-gpt/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "What is machine learning?"
  }'
```

### Example 3: With Conversation History

```bash
curl -X POST "http://localhost:8000/api/v1/learning-gpt/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "user_message": "Can you give me an example?",
    "conversation_history": [
      {
        "role": "user",
        "content": "What is machine learning?"
      },
      {
        "role": "assistant",
        "content": "Machine learning is a branch of AI where computers learn from data..."
      }
    ]
  }'
```

### Example 4: JavaScript/Fetch

```javascript
const response = await fetch('http://localhost:8000/api/v1/learning-gpt/chat', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    user_message: 'Explain Python functions',
    conversation_history: []
  })
});

const data = await response.json();
console.log(data.response);
```

### Example 5: Python

```python
import requests

response = requests.post(
    'http://localhost:8000/api/v1/learning-gpt/chat',
    json={
        'user_message': 'What is quantum computing?',
        'conversation_history': []
    }
)

result = response.json()
print(result['response'])
```

## Testing

Run the test suite:

```bash
# Make sure the server is running
uvicorn app.main:app --reload

# In another terminal
python test_learning_gpt.py
```

## Conversation History Management

Learning GPT automatically maintains the last **10 messages** (5 exchanges) to keep context while avoiding token limits.

**Best Practices:**
1. Include `conversation_history` from previous responses for context
2. Let the system manage history automatically (last 10 messages kept)
3. Start fresh conversations by omitting or passing empty `conversation_history`

## Differences from Main Chat

| Feature | Learning GPT | Main Chat (RAG) |
|---------|-------------|-----------------|
| **Knowledge Source** | Pure GPT knowledge | Course documents + GPT |
| **Document Search** | ❌ No | ✅ Yes |
| **RAG Pipeline** | ❌ No | ✅ Yes |
| **Use Case** | General learning | Course-specific Q&A |
| **Response Speed** | ⚡ Faster | Slower (retrieval) |
| **Citations** | ❌ No | ✅ Yes |
| **Context** | Conversation history | Documents + history |

## Configuration

Learning GPT uses these settings:

- **Model**: `gpt-4o-mini` (fast and cost-effective)
- **Temperature**: `0.7` (balanced creativity)
- **Max Tokens**: `800` (reasonable response length)
- **Frequency Penalty**: `0.3` (reduce repetition)
- **Presence Penalty**: `0.3` (encourage diverse topics)

## Swagger Documentation

Access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

Look for the **"learning-gpt"** tag/section in Swagger.

## Architecture

```
📁 app/
├── 📁 services/
│   └── learning_gpt.py          # Core chatbot logic
├── 📁 models/
│   └── learning_gpt.py          # Pydantic models
└── 📁 api/routes/
    └── learning_gpt.py          # FastAPI routes
```

### Components

1. **Service Layer** (`services/learning_gpt.py`)
   - `generate_learning_gpt_response()` - Main logic
   - OpenAI API integration
   - Conversation history management
   - Error handling

2. **Models** (`models/learning_gpt.py`)
   - `LearningGPTRequest` - Request validation
   - `LearningGPTResponse` - Response structure

3. **Routes** (`api/routes/learning_gpt.py`)
   - `POST /chat` - Main chat endpoint
   - `GET /info` - Information endpoint

## Error Handling

Learning GPT includes robust error handling:

- **Validation errors** (400): Invalid input
- **API errors** (500): OpenAI API issues
- **Fallback responses**: Graceful degradation

## Future Enhancements

Potential improvements:

- [ ] User authentication and tracking
- [ ] Conversation persistence (database)
- [ ] Multi-language support
- [ ] Voice input/output
- [ ] Learning analytics
- [ ] Custom system prompts per user
- [ ] Integration with main course system

## Support

For issues or questions:
1. Check Swagger docs: http://localhost:8000/api/docs
2. Review test suite: `test_learning_gpt.py`
3. Check logs: `./logs/ai_coach.log`

---

**Created**: January 21, 2026  
**Version**: 1.0.0  
**Status**: ✅ Production Ready
