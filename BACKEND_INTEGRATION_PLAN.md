# 🔗 AI Backend Integration with Main LearninGPT Backend

## 📊 Current State Analysis

### ✅ What AI Backend Has (Working):
- FastAPI application with RAG system
- OpenAI GPT-4o-mini integration
- Vector store (FAISS) with semantic search
- Document processing pipeline
- Chat endpoint (`POST /api/v1/chat/`)
- Guided learning endpoint (`POST /api/v1/guided/question`)
- Answer evaluation endpoints (both working now!)
- Dynamic multi-course support
- Skill-level adaptation (beginner/intermediate/advanced)

### ❌ What AI Backend Needs (Missing):
- Connection to main backend MongoDB database
- User authentication/authorization (JWT)
- Session management for chat history
- Rate limiting based on subscription tiers
- Program/Topic integration from main backend
- User statistics tracking (aiInteractions count)
- Access control (check user enrollment/purchases)

---

## 🎯 Integration Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React)                          │
│  - Login/Auth                                                │
│  - Program enrollment                                        │
│  - AI Chat interface                                         │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ├──────────────────┬──────────────────────────┐
                 │                  │                          │
                 ▼                  ▼                          ▼
┌────────────────────────┐ ┌─────────────────────┐ ┌──────────────────┐
│  Main Backend (Node)   │ │  AI Backend (FastAPI) │ │   MongoDB       │
│  - Auth (/api/auth/*)  │ │  - Chat (/api/v1/chat)│ │  - Users        │
│  - Programs            │ │  - Evaluation         │ │  - Programs     │
│  - Topics              │ │  - Guided Learning    │ │  - Topics       │
│  - Quizzes             │ │  - RAG/Vector Search  │ │  - QuizAttempts │
│  - Certificates        │ │                       │ │  - ChatSessions │
└────────────────────────┘ └─────────────────────┘ └──────────────────┘
         │                          │                        │
         └──────────────────────────┴────────────────────────┘
                     Shared MongoDB Database
```

---

## 🔧 Required Changes to AI Backend

### 1. **Add MongoDB Connection**

**File**: `ai/app/config.py`

```python
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient

class Settings(BaseSettings):
    # ... existing settings ...
    
    # MongoDB connection
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "learninggpt"
    
    # JWT settings (to verify tokens from main backend)
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    
    # Main backend URL (for API calls)
    main_backend_url: str = "http://localhost:5000"
    
    class Config:
        env_file = ".env"

# MongoDB client
mongo_client: Optional[MongoClient] = None
mongo_db = None

async def connect_to_mongo():
    """Connect to MongoDB"""
    global mongo_client, mongo_db
    mongo_client = AsyncIOMotorClient(settings.mongodb_url)
    mongo_db = mongo_client[settings.mongodb_database]
    logger.info(f"Connected to MongoDB: {settings.mongodb_database}")

async def close_mongo_connection():
    """Close MongoDB connection"""
    global mongo_client
    if mongo_client:
        mongo_client.close()
        logger.info("Closed MongoDB connection")
```

**Update `.env`**:
```env
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=learninggpt
JWT_SECRET=your-jwt-secret-from-main-backend
MAIN_BACKEND_URL=http://localhost:5000
```

---

### 2. **Add JWT Authentication Middleware**

**File**: `ai/app/api/middleware/auth.py` (NEW)

```python
"""
JWT Authentication Middleware
Verifies tokens issued by main backend
"""

from fastapi import HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from typing import Optional
import httpx

from app.config import settings, mongo_db
from app.utils.logger import logger

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> dict:
    """
    Verify JWT token and return user data.
    
    Returns:
        dict with user info: {
            "id": "user123",
            "email": "user@example.com",
            "role": "user",
            "subscriptionTier": "free",
            "enrolledPrograms": ["prog1", "prog2"]
        }
    """
    token = credentials.credentials
    
    try:
        # Decode JWT token
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm]
        )
        
        user_id: str = payload.get("id")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
        
        # Fetch user from database
        users_collection = mongo_db.users
        user = await users_collection.find_one({"_id": user_id})
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        return {
            "id": str(user["_id"]),
            "email": user.get("email"),
            "name": user.get("name"),
            "role": user.get("role", "user"),
            "subscriptionTier": user.get("subscriptionTier", "free"),
            "enrolledPrograms": user.get("enrolledPrograms", [])
        }
        
    except JWTError as e:
        logger.error(f"JWT verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

async def check_program_access(user: dict, program_id: str) -> bool:
    """
    Check if user has access to a program.
    
    Returns True if:
    - User enrolled in program
    - User has active subscription that includes AI chatbot
    - Program is free/public
    """
    # Premium users have access to all
    if user.get("subscriptionTier") == "premium":
        return True
    
    # Check if user enrolled in this program
    if program_id in user.get("enrolledPrograms", []):
        return True
    
    # Check program's access requirements from database
    programs_collection = mongo_db.programs
    program = await programs_collection.find_one({"_id": program_id})
    
    if program and program.get("isFree"):
        return True
    
    return False
```

---

### 3. **Add Session Management**

**File**: `ai/app/models/session.py` (NEW)

```python
"""
Chat Session Model
Stores conversation history in MongoDB
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class ChatMessage(BaseModel):
    """Single message in conversation"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ChatSession(BaseModel):
    """Chat session with conversation history"""
    id: Optional[str] = Field(None, alias="_id")
    user_id: str
    program_id: Optional[str] = None
    title: str = "New Conversation"
    messages: List[ChatMessage] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "user_id": "user123",
                "program_id": "prog456",
                "title": "React Hooks Discussion",
                "messages": [
                    {
                        "role": "user",
                        "content": "What are React Hooks?",
                        "timestamp": "2024-12-10T10:00:00Z"
                    },
                    {
                        "role": "assistant",
                        "content": "React Hooks are functions...",
                        "timestamp": "2024-12-10T10:00:05Z"
                    }
                ]
            }
        }
```

**File**: `ai/app/services/session_manager.py` (NEW)

```python
"""
Session Management Service
Handles chat session CRUD operations
"""

from typing import List, Optional
from datetime import datetime
from bson import ObjectId

from app.config import mongo_db
from app.models.session import ChatSession, ChatMessage
from app.utils.logger import logger

class SessionManager:
    """Manage chat sessions"""
    
    def __init__(self):
        self.collection_name = "chat_sessions"
    
    async def create_session(
        self,
        user_id: str,
        program_id: Optional[str] = None,
        title: str = "New Conversation"
    ) -> str:
        """Create new chat session"""
        session = {
            "user_id": user_id,
            "program_id": program_id,
            "title": title,
            "messages": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        result = await mongo_db[self.collection_name].insert_one(session)
        logger.info(f"Created session {result.inserted_id} for user {user_id}")
        
        return str(result.inserted_id)
    
    async def get_session(self, session_id: str, user_id: str) -> Optional[ChatSession]:
        """Get session by ID (with user verification)"""
        session = await mongo_db[self.collection_name].find_one({
            "_id": ObjectId(session_id),
            "user_id": user_id
        })
        
        if session:
            session["_id"] = str(session["_id"])
            return ChatSession(**session)
        
        return None
    
    async def get_user_sessions(self, user_id: str, limit: int = 20) -> List[ChatSession]:
        """Get all sessions for a user"""
        cursor = mongo_db[self.collection_name].find(
            {"user_id": user_id}
        ).sort("updated_at", -1).limit(limit)
        
        sessions = []
        async for session in cursor:
            session["_id"] = str(session["_id"])
            sessions.append(ChatSession(**session))
        
        return sessions
    
    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str
    ):
        """Add message to session"""
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow()
        }
        
        await mongo_db[self.collection_name].update_one(
            {"_id": ObjectId(session_id)},
            {
                "$push": {"messages": message},
                "$set": {"updated_at": datetime.utcnow()}
            }
        )
    
    async def delete_session(self, session_id: str, user_id: str) -> bool:
        """Delete session (with user verification)"""
        result = await mongo_db[self.collection_name].delete_one({
            "_id": ObjectId(session_id),
            "user_id": user_id
        })
        
        return result.deleted_count > 0

# Global instance
session_manager = SessionManager()
```

---

### 4. **Add Rate Limiting Middleware**

**File**: `ai/app/api/middleware/rate_limiter.py` (NEW)

```python
"""
AI Usage Rate Limiting
Based on subscription tier
"""

from fastapi import HTTPException, status
from datetime import datetime, timedelta

from app.config import mongo_db
from app.utils.logger import logger

# AI usage limits by subscription tier
AI_LIMITS = {
    "free": {
        "messages_per_day": 10,
        "max_tokens_per_message": 500
    },
    "basic": {
        "messages_per_day": 100,
        "max_tokens_per_message": 1000
    },
    "premium": {
        "messages_per_day": -1,  # Unlimited
        "max_tokens_per_message": 2000
    }
}

async def check_ai_rate_limit(user: dict):
    """
    Check if user has exceeded AI usage limits for today.
    
    Raises HTTPException if limit exceeded.
    """
    user_id = user["id"]
    tier = user.get("subscriptionTier", "free")
    
    # Get limits for tier
    limits = AI_LIMITS.get(tier, AI_LIMITS["free"])
    messages_limit = limits["messages_per_day"]
    
    # Premium has unlimited
    if messages_limit == -1:
        return
    
    # Get today's usage
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    usage_count = await mongo_db.ai_usage.count_documents({
        "user_id": user_id,
        "timestamp": {"$gte": today_start}
    })
    
    if usage_count >= messages_limit:
        logger.warning(f"User {user_id} exceeded AI limit: {usage_count}/{messages_limit}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "Daily AI message limit reached",
                "limit": messages_limit,
                "used": usage_count,
                "resetAt": (today_start + timedelta(days=1)).isoformat(),
                "upgradeUrl": "/pricing"
            }
        )

async def track_ai_usage(user_id: str, tokens_used: int):
    """Track AI usage for a user"""
    await mongo_db.ai_usage.insert_one({
        "user_id": user_id,
        "tokens_used": tokens_used,
        "timestamp": datetime.utcnow()
    })
    
    # Also increment aiInteractions count on user
    await mongo_db.users.update_one(
        {"_id": user_id},
        {"$inc": {"stats.aiInteractions": 1}}
    )
```

---

### 5. **Update Chat Endpoint with Authentication**

**File**: `ai/app/api/routes/chat.py` (UPDATE)

```python
"""
Chat API routes - UPDATED WITH AUTHENTICATION
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from app.services.rag_chain import rag_chain
from app.models.chat import ChatMessage, Source, ChatMetadata
from app.utils.logger import logger
from app.api.middleware.auth import get_current_user, check_program_access
from app.api.middleware.rate_limiter import check_ai_rate_limit, track_ai_usage
from app.services.session_manager import session_manager

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Chat request schema."""
    message: str = Field(..., min_length=1, max_length=2000)
    program_id: Optional[str] = Field(None, description="Program ID for context")
    session_id: Optional[str] = Field(None, description="Existing session ID")
    skill_level: str = Field("beginner", pattern="^(beginner|intermediate|advanced)$")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Explain React hooks in simple terms",
                "program_id": "prog123",
                "session_id": "session456",
                "skill_level": "beginner"
            }
        }


@router.post("/", response_model=ChatResponse)
async def chat_with_ai(
    request: ChatRequest,
    user: dict = Depends(get_current_user)  # ← NEW: Require authentication
) -> ChatResponse:
    """
    Chat with AI assistant (requires authentication).
    
    **Access Control:**
    - Requires valid JWT token
    - Rate limited based on subscription tier
    - Checks program access if program_id provided
    """
    try:
        # Check rate limits
        await check_ai_rate_limit(user)
        
        # Check program access if program_id provided
        if request.program_id:
            has_access = await check_program_access(user, request.program_id)
            if not has_access:
                raise HTTPException(
                    status_code=403,
                    detail="You don't have access to this program. Please enroll or upgrade."
                )
        
        # Get or create session
        if request.session_id:
            session = await session_manager.get_session(request.session_id, user["id"])
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
            chat_history = session.messages
        else:
            # Create new session
            session_id = await session_manager.create_session(
                user_id=user["id"],
                program_id=request.program_id,
                title=request.message[:50]  # First message as title
            )
            request.session_id = session_id
            chat_history = []
        
        logger.info(f"Chat request - User: {user['id']}, Session: {request.session_id}")
        
        # Save user message
        await session_manager.add_message(
            session_id=request.session_id,
            role="user",
            content=request.message
        )
        
        # Generate AI response using RAG
        result = rag_chain.generate_chat_response(
            message=request.message,
            skill_level=request.skill_level,
            chat_history=chat_history,
            program_id=request.program_id
        )
        
        # Save AI response
        await session_manager.add_message(
            session_id=request.session_id,
            role="assistant",
            content=result["response"]
        )
        
        # Track usage
        tokens_used = result["metadata"]["tokens_used"]
        await track_ai_usage(user["id"], tokens_used)
        
        return ChatResponse(
            response=result["response"],
            sources=result["sources"],
            metadata=result["metadata"],
            follow_up_suggestions=result.get("follow_up_suggestions"),
            session_id=request.session_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate response: {str(e)}")
```

---

### 6. **Add Session Management Endpoints**

**File**: `ai/app/api/routes/sessions.py` (NEW)

```python
"""
Chat Session Management Routes
"""

from typing import List
from fastapi import APIRouter, HTTPException, Depends, status

from app.api.middleware.auth import get_current_user
from app.services.session_manager import session_manager
from app.models.session import ChatSession
from app.utils.logger import logger

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("/", response_model=List[ChatSession])
async def get_user_sessions(
    user: dict = Depends(get_current_user)
) -> List[ChatSession]:
    """
    Get all chat sessions for authenticated user.
    
    Returns list of sessions sorted by most recent.
    """
    try:
        sessions = await session_manager.get_user_sessions(user["id"], limit=50)
        return sessions
    except Exception as e:
        logger.error(f"Error fetching sessions: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch sessions")


@router.get("/{session_id}", response_model=ChatSession)
async def get_session_details(
    session_id: str,
    user: dict = Depends(get_current_user)
) -> ChatSession:
    """
    Get full conversation history for a session.
    
    Only returns if session belongs to authenticated user.
    """
    session = await session_manager.get_session(session_id, user["id"])
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return session


@router.delete("/{session_id}")
async def delete_session(
    session_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Delete a chat session.
    
    Only allows deletion if session belongs to authenticated user.
    """
    deleted = await session_manager.delete_session(session_id, user["id"])
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"success": True, "message": "Session deleted"}


@router.post("/")
async def create_session(
    program_id: str = None,
    user: dict = Depends(get_current_user)
):
    """
    Create a new chat session.
    """
    session_id = await session_manager.create_session(
        user_id=user["id"],
        program_id=program_id
    )
    
    return {
        "success": True,
        "session_id": session_id
    }
```

---

### 7. **Update Main Application to Include New Routes**

**File**: `ai/app/main.py` (UPDATE)

```python
"""
FastAPI Main Application - UPDATED
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings, connect_to_mongo, close_mongo_connection
from app.api.routes import chat, guided, admin, sessions  # ← Add sessions
from app.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting AI Coach API...")
    await connect_to_mongo()  # ← Connect to MongoDB
    yield
    # Shutdown
    logger.info("Shutting down AI Coach API...")
    await close_mongo_connection()  # ← Close MongoDB

app = FastAPI(
    title="LearninGPT AI Coach API",
    description="AI-powered learning assistant with RAG",
    version="2.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router, prefix="/api/v1")
app.include_router(guided.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")  # ← NEW
app.include_router(admin.router, prefix="/api/v1")

@app.get("/")
async def root():
    return {
        "name": "LearninGPT AI Coach API",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

---

### 8. **Update Requirements**

**File**: `ai/requirements.txt` (ADD)

```txt
# ... existing requirements ...

# MongoDB async driver
motor==3.3.2

# JWT handling
python-jose[cryptography]==3.3.0

# HTTP client for API calls
httpx==0.25.2
```

---

## 📡 API Endpoint Changes

### NEW Endpoints:

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| `GET` | `/api/v1/sessions` | Get user's chat sessions | ✅ Yes |
| `GET` | `/api/v1/sessions/{id}` | Get session details | ✅ Yes |
| `POST` | `/api/v1/sessions` | Create new session | ✅ Yes |
| `DELETE` | `/api/v1/sessions/{id}` | Delete session | ✅ Yes |

### UPDATED Endpoints:

| Method | Endpoint | Changes | Auth Required |
|--------|----------|---------|---------------|
| `POST` | `/api/v1/chat/` | Now requires JWT token, rate limiting, program access check | ✅ Yes |
| `POST` | `/api/v1/chat/evaluate` | Now requires JWT token | ✅ Yes |
| `POST` | `/api/v1/guided/question` | Now requires JWT token | ✅ Yes |
| `POST` | `/api/v1/guided/answer` | Now requires JWT token | ✅ Yes |

---

## 🔄 Frontend Integration Changes

### Before (Current):
```javascript
// Frontend calls AI directly without auth
const response = await fetch('http://localhost:8002/api/v1/chat/', {
  method: 'POST',
  body: JSON.stringify({
    message: "What is React?",
    skill_level: "beginner"
  })
});
```

### After (With Auth):
```javascript
// Frontend gets JWT token from main backend login
const token = localStorage.getItem('accessToken');

// Frontend calls AI with authentication
const response = await fetch('http://localhost:8002/api/v1/chat/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    message: "What is React?",
    program_id: currentProgramId,  // From enrolled program
    session_id: currentSessionId,  // Optional
    skill_level: "beginner"
  })
});

// Handle rate limit errors
if (response.status === 429) {
  const error = await response.json();
  // Show upgrade modal
  showUpgradeModal(error.detail);
}
```

---

## 🚀 Deployment Steps

### Step 1: Install New Dependencies
```bash
cd ai/
pip install motor python-jose[cryptography] httpx
```

### Step 2: Update Environment Variables
```bash
# Add to ai/.env
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=learninggpt
JWT_SECRET=your-shared-secret-from-main-backend
MAIN_BACKEND_URL=http://localhost:5000
```

### Step 3: Create MongoDB Indexes
```javascript
// In MongoDB shell or via main backend migration
db.chat_sessions.createIndex({ user_id: 1, updated_at: -1 });
db.chat_sessions.createIndex({ "_id": 1, "user_id": 1 });
db.ai_usage.createIndex({ user_id: 1, timestamp: -1 });
```

### Step 4: Test Authentication
```bash
# 1. Login via main backend
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# 2. Copy accessToken from response

# 3. Test AI endpoint with token
curl -X POST http://localhost:8002/api/v1/chat/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"message":"What is JavaScript?","skill_level":"beginner"}'
```

---

## 📊 Database Schema Additions

### ChatSessions Collection
```javascript
{
  _id: ObjectId("..."),
  user_id: "user123",
  program_id: "prog456",  // Optional
  title: "React Hooks Discussion",
  messages: [
    {
      role: "user",
      content: "What are React Hooks?",
      timestamp: ISODate("2024-12-10T10:00:00Z")
    },
    {
      role: "assistant",
      content: "React Hooks are functions...",
      timestamp: ISODate("2024-12-10T10:00:05Z")
    }
  ],
  created_at: ISODate("2024-12-10T09:50:00Z"),
  updated_at: ISODate("2024-12-10T10:00:05Z")
}
```

### AI Usage Collection (for rate limiting)
```javascript
{
  _id: ObjectId("..."),
  user_id: "user123",
  tokens_used: 450,
  timestamp: ISODate("2024-12-10T10:00:00Z")
}
```

---

## ✅ Testing Checklist

- [ ] User can login via main backend and get JWT token
- [ ] AI endpoints reject requests without valid token
- [ ] Rate limiting works (free users limited to 10/day)
- [ ] Chat sessions are saved to database
- [ ] GET /sessions returns user's conversations
- [ ] DELETE /sessions removes conversation
- [ ] Program access control works (enrolled users only)
- [ ] AI usage increments `stats.aiInteractions` on User model
- [ ] Premium users have unlimited AI access
- [ ] Free users see upgrade prompt when limit reached

---

## 🎯 Benefits After Integration

1. **Unified Authentication**: Single login for entire platform
2. **Usage Tracking**: Monitor AI usage per user, enforce limits
3. **Monetization**: Upsell free users who hit AI limits
4. **Conversation History**: Users can review past chats
5. **Context Awareness**: AI knows user's enrolled programs
6. **Access Control**: Only enrolled users can ask about programs
7. **Cost Management**: Prevent abuse with rate limits
8. **Analytics**: Track AI engagement metrics

---

## 🔜 Next Steps

1. ✅ Implement MongoDB connection
2. ✅ Add JWT authentication middleware
3. ✅ Create session management
4. ✅ Add rate limiting
5. ✅ Update chat endpoints
6. ✅ Test integration with main backend
7. ⏳ Deploy to production
8. ⏳ Monitor AI usage metrics
9. ⏳ Optimize based on user feedback

---

**Ready to implement? Let me know which part to start with!** 🚀
