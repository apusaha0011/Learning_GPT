# AI Coach Backend - Quick Start Guide

## Prerequisites
✅ Python 3.10+ installed
✅ Virtual environment created and activated
✅ Dependencies installed (`pip install -r requirements.txt`)
✅ OpenAI API key added to `.env` file

## Step-by-Step Startup

### 1. Activate Virtual Environment
```powershell
cd ai
.\venv\Scripts\Activate.ps1
```

### 2. Build the Vector Database (First Time Only)
Process documents and build FAISS index:
```powershell
# Process documents to extract chunks
python -m app.services.document_processor

# Build vector index from chunks
python -m app.services.vector_store
```

Expected output:
```
Processing: ENG_Module1_Scrum.docx
  ✓ Extracted 7 chunks
Processing: ENG_Module2_Scrum_Roles.docx
  ✓ Extracted 8 chunks
...
Building FAISS index from 50 chunks...
  ✓ Index saved to data/vector_store/faiss_index.bin
```

### 3. Start the API Server
```powershell
uvicorn app.main:app --reload --port 8001
```

Server will start at: **http://localhost:8001**

### 4. Test the API

#### Option A: Use Swagger UI (Recommended)
Open in browser: http://localhost:8001/api/docs

#### Option B: Use PowerShell (curl)
```powershell
# Test chat endpoint
$body = @{
    message = "What is a Sprint in Scrum?"
    skill_level = "beginner"
    session_id = "test-session-001"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8001/api/v1/chat/" -Method Post -Body $body -ContentType "application/json"
```

### 5. Verify Health
```powershell
curl http://localhost:8001/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": 1234567890.123
}
```

---

## API Endpoints

### Chat API (`/api/v1/chat/`)
Free questions mode - ask anything about Scrum.

**Request:**
```json
{
  "message": "What are the Scrum values?",
  "skill_level": "beginner",
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "chat_history": []
}
```

**Response:**
```json
{
  "response": "The five Scrum values are...",
  "sources": [
    {
      "module": "ENG_Module1_Scrum.docx",
      "chunk_id": 3,
      "relevance": 0.92,
      "content_preview": "Scrum values include..."
    }
  ],
  "metadata": {
    "tokens_used": 450,
    "response_time_ms": 1200,
    "model_used": "gpt-4-turbo-preview",
    "skill_level": "beginner"
  },
  "follow_up_suggestions": [
    "How do Scrum values relate to Agile principles?",
    "Can you give examples of these values in practice?"
  ]
}
```

### Guided Learning API (`/api/v1/guided/question`)
Get AI-generated questions for structured learning.

**Request:**
```json
{
  "module_number": 1,
  "skill_level": "beginner",
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response:**
```json
{
  "question": "Can you explain the three pillars of Scrum?",
  "expected_topics": ["transparency", "inspection", "adaptation"],
  "hints": ["Review Module 1: Introduction to Scrum"],
  "difficulty": "beginner",
  "module_number": 1,
  "module_title": "Introduction to Scrum"
}
```

### Admin API (`/api/v1/admin/status`)
System health and statistics.

**Request:**
```powershell
curl http://localhost:8001/api/v1/admin/status
```

**Response:**
```json
{
  "status": "healthy",
  "vector_store": {
    "initialized": true,
    "total_chunks": 50,
    "unique_sources": 7,
    "skill_levels": ["beginner", "intermediate", "advanced"]
  },
  "configuration": {
    "llm_model": "gpt-4-turbo-preview",
    "embedding_model": "all-MiniLM-L6-v2",
    "chunk_size": 500,
    "top_k_results": 3
  },
  "modules": 6
}
```

---

## Troubleshooting

### Error: "Could not import module app.main"
**Solution:** Make sure you're in the `ai/` directory and venv is activated:
```powershell
cd ai
.\venv\Scripts\Activate.ps1
```

### Error: "Vector store not found"
**Solution:** Build the index first:
```powershell
python -m app.services.document_processor
python -m app.services.vector_store
```

Or use the API endpoint:
```powershell
curl -X POST http://localhost:8001/api/v1/admin/rebuild-index
```

### Error: "OpenAI API key not found"
**Solution:** Check your `.env` file:
```env
OPENAI_API_KEY=sk-your-actual-key-here
SESSION_SECRET_KEY=any-random-string-here
```

### Chunking Error: "max() arg is an empty sequence"
**Solution:** This has been fixed! The document processor now handles edge cases where no sentence boundaries are found.

### Server won't start on port 8001
**Solution:** Port already in use. Either:
- Kill the process using port 8001
- Or change port: `uvicorn app.main:app --reload --port 8002`

---

## Integration with Frontend

Your React frontend (`src/Pages/Dashboard/Dashboard.jsx`) should call:

```javascript
// Chat API call
const response = await fetch('http://localhost:8001/api/v1/chat/', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: userQuestion,
    skill_level: skillLevel,
    session_id: sessionId,
    chat_history: previousMessages
  })
});

const data = await response.json();
console.log(data.response); // AI response
console.log(data.sources);  // Source citations
```

---

## Maintenance

### Rebuild Index After Document Updates
```powershell
# Via API (recommended)
curl -X POST http://localhost:8001/api/v1/admin/rebuild-index

# Or manually
python -m app.services.document_processor
python -m app.services.vector_store
```

### View Logs
```powershell
# Real-time logs
Get-Content ai/logs/ai_coach.log -Wait -Tail 50

# Or via API
curl http://localhost:8001/api/v1/admin/logs?lines=100
```

### Test Vector Search
```powershell
python -m app.services.vector_store test "What is Sprint Planning?"
```

---

## Production Deployment

### Environment Variables
Create `.env.production`:
```env
OPENAI_API_KEY=sk-prod-key
ENVIRONMENT=production
DEBUG=False
CORS_ORIGINS=https://yourdomain.com
LOG_LEVEL=WARNING
```

### Run with Gunicorn
```bash
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8001
```

### Docker (Optional)
```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

---

## Next Steps

1. ✅ Start the server
2. ✅ Test with Swagger UI
3. ✅ Integrate with frontend
4. 🔄 Implement answer evaluation endpoint (TODO)
5. 🔄 Add user analytics and tracking
6. 🔄 Implement premium features

---

**Questions?** Check logs at `ai/logs/ai_coach.log` or API docs at http://localhost:8001/api/docs
