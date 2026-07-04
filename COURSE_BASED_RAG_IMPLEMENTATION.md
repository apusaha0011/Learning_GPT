# 📂 Dynamic Course-based RAG System - Implementation Complete

## Overview

The AI backend has been updated to support **dynamic document processing per course**. Instead of using static documents, the system now:

1. **Processes documents from URLs** dynamically based on `course_id`
2. **Maintains separate vector indexes** for each course
3. **Uses `course_id`** instead of `session_id` for all API calls

---

## 🆕 New API Endpoints

### 1. Process Course Documents

**Endpoint:** `POST /api/v1/admin/course/process-documents`

Process and index documents for a specific course.

**Request Body:**
```json
{
    "file_paths": [
        "http://10.10.7.57:5000/storage/documents/doc_1768165795160-758718260.pdf",
        "http://10.10.7.57:5000/storage/documents/doc_1768165762845-273426185.pdf",
        "http://10.10.7.57:5000/storage/documents/doc_1768165744459-592399068.pdf"
    ],
    "course_id": "course_scrum_master_2024"
}
```

**Response:**
```json
{
    "status": "success",
    "message": "Processed and indexed documents for course course_scrum_master_2024",
    "course_id": "course_scrum_master_2024",
    "total_files": 3,
    "new_files_processed": 3,
    "total_chunks": 150,
    "errors": null
}
```

**Features:**
- ✅ Downloads documents from HTTP/HTTPS URLs
- ✅ Supports PDF and DOCX files
- ✅ Automatically skips already-indexed documents
- ✅ Incrementally adds new documents to existing index

---

### 2. Get Course Status

**Endpoint:** `GET /api/v1/admin/course/{course_id}/status`

Get statistics about indexed documents for a course.

**Response:**
```json
{
    "status": "initialized",
    "course_id": "course_scrum_master_2024",
    "total_chunks": 150,
    "total_documents": 3,
    "documents": [
        "http://10.10.7.57:5000/storage/documents/doc_1.pdf",
        "http://10.10.7.57:5000/storage/documents/doc_2.pdf",
        "http://10.10.7.57:5000/storage/documents/doc_3.pdf"
    ],
    "index_path": "data/vector_store/course_course_scrum_master_2024/faiss_index.bin"
}
```

---

### 3. List All Courses

**Endpoint:** `GET /api/v1/admin/courses`

List all courses that have indexed documents.

**Response:**
```json
{
    "courses": ["course_scrum_master_2024", "course_agile_basics", "course_product_owner"],
    "total": 3
}
```

---

### 4. Delete Course Index

**Endpoint:** `DELETE /api/v1/admin/course/{course_id}`

Delete all indexed documents for a course.

**Response:**
```json
{
    "status": "success",
    "message": "Deleted index for course course_scrum_master_2024"
}
```

---

## 📝 Updated API Endpoints

### Chat API (Updated)

**Endpoint:** `POST /api/v1/chat/`

**Old Request (session_id):**
```json
{
    "message": "What is a Sprint in Scrum?",
    "skill_level": "beginner",
    "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**New Request (course_id):**
```json
{
    "message": "What is a Sprint in Scrum?",
    "skill_level": "beginner",
    "course_id": "course_scrum_master_2024"
}
```

---

### Evaluate API (Updated)

**Endpoint:** `POST /api/v1/chat/evaluate`

**New Request:**
```json
{
    "question": "What is Scrum?",
    "user_answer": "Scrum is a framework for managing complex projects...",
    "skill_level": "beginner",
    "course_id": "course_scrum_master_2024",
    "expected_topics": ["Scrum framework", "Sprints"]
}
```

---

### Guided Question API (Updated)

**Endpoint:** `POST /api/v1/guided/question`

**New Request:**
```json
{
    "module_number": 1,
    "skill_level": "beginner",
    "course_id": "course_scrum_master_2024"
}
```

---

### Guided Answer API (Updated)

**Endpoint:** `POST /api/v1/guided/answer`

**New Request:**
```json
{
    "question": "What are the three pillars of Scrum?",
    "user_answer": "Transparency, Inspection, and Adaptation",
    "module_number": 1,
    "skill_level": "beginner",
    "course_id": "course_scrum_master_2024"
}
```

---

## 🏗️ Architecture Changes

### New Files Created

| File | Purpose |
|------|---------|
| `app/services/course_vector_store.py` | Per-course vector store with FAISS indexing |

### Modified Files

| File | Changes |
|------|---------|
| `app/api/routes/admin.py` | Added course document processing endpoints |
| `app/api/routes/chat.py` | Changed `session_id` → `course_id` |
| `app/api/routes/guided.py` | Changed `session_id` → `course_id` |
| `app/services/rag_chain.py` | Added course_vector_store support |
| `app/main.py` | Added new Swagger tag for admin-course |

### Storage Structure

```
data/vector_store/
├── course_scrum_master_2024/
│   ├── faiss_index.bin    # FAISS vector index
│   └── metadata.json      # Document chunks metadata
├── course_agile_basics/
│   ├── faiss_index.bin
│   └── metadata.json
└── course_product_owner/
    ├── faiss_index.bin
    └── metadata.json
```

---

## 🔄 Workflow

### 1. When New Course is Created

```
Frontend → Backend Database → AI Backend

POST /api/v1/admin/course/process-documents
{
    "file_paths": ["http://...doc1.pdf", "http://...doc2.pdf"],
    "course_id": "new_course_123"
}
```

### 2. When New Document is Added to Course

```
Same endpoint - it automatically skips existing documents:

POST /api/v1/admin/course/process-documents
{
    "file_paths": ["http://...doc1.pdf", "http://...doc2.pdf", "http://...NEW_doc3.pdf"],
    "course_id": "new_course_123"
}

Response:
{
    "new_files_processed": 1,  // Only the new doc
    "total_chunks": 200        // All docs combined
}
```

### 3. When Student Chats

```
POST /api/v1/chat/
{
    "message": "What is a Sprint?",
    "skill_level": "beginner",
    "course_id": "new_course_123"   // ← Searches THIS course's documents
}
```

---

## 📌 Key Points

### What Changed
- ❌ Removed: `session_id` in chat/guided APIs
- ✅ Added: `course_id` in all APIs
- ✅ Added: Dynamic document processing from URLs
- ✅ Added: Per-course vector indexes
- ✅ Added: Course management endpoints (list, status, delete)

### How It Works
1. **Documents from Database** → Send URLs to AI backend
2. **AI Backend Downloads** → Extracts text from PDF/DOCX
3. **Chunks and Indexes** → Creates FAISS index per course
4. **Chat Uses course_id** → Searches correct course's documents

### Backward Compatibility
- Old static vector store still exists for legacy support
- If `course_id` is not provided, falls back to static index

---

## 🚀 Testing

### Start Server
```bash
cd ai
python -m uvicorn app.main:app --host 10.10.7.82 --port 8008 --reload
```

### Access Swagger UI
```
http://10.10.7.82:8008/api/docs
```

### Test Flow

1. **Process Documents:**
   - Go to `/admin/course/process-documents`
   - Submit course documents with course_id

2. **Check Status:**
   - Go to `/admin/course/{course_id}/status`
   - Verify documents are indexed

3. **Chat:**
   - Go to `/chat/`
   - Send message with same course_id
   - Verify response uses course documents

---

## ✅ Implementation Complete

- [x] Course-based vector store created
- [x] Document processing API added
- [x] Chat API updated (session_id → course_id)
- [x] Evaluate API updated
- [x] Guided APIs updated
- [x] Swagger documentation updated
- [x] Per-course storage structure
- [x] Incremental document indexing

**Status:** Ready for testing and integration with frontend/backend database.
