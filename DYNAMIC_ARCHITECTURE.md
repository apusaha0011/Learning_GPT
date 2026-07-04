# 🚀 AI Coach Backend - NOW FULLY DYNAMIC & MULTI-COURSE READY

## ✅ What Changed: Dynamic & Adaptable Architecture

Your AI Coach backend has been transformed from a Scrum-specific system to a **fully dynamic, multi-course learning platform**!

---

## 🎯 Key Improvements

### 1. **No More Hardcoded Content** ✅

**Before:**
- Hardcoded Scrum module titles
- Hardcoded fallback suggestions mentioning "Sprint", "Scrum roles", etc.
- Fixed module metadata in code

**After:**
- All content loaded dynamically from configuration
- Fallback suggestions generated from available course materials
- Module metadata auto-discovered from processed documents

### 2. **Multi-Course Support** 🎓

**New Course Configuration System:**
```json
// data/courses_config.json
{
  "scrum-master": {
    "name": "Scrum Master Certification",
    "modules": { "1": {...}, "2": {...} }
  },
  "pmp-certification": {
    "name": "PMP Project Management",
    "modules": { "1": {...}, "2": {...} }
  },
  "agile-coaching": {
    "name": "Agile Coaching Program",
    "modules": { "1": {...}, "2": {...} }
  }
}
```

**API Support:**
```javascript
// Frontend can now specify which course
POST /api/v1/chat/
{
  "message": "What is a Sprint?",
  "skill_level": "beginner",
  "session_id": "...",
  "program_id": "scrum-master"  // ← Course selector
}
```

### 3. **Dynamic Module Discovery** 📂

**Before:**
```python
# Hardcoded list
MODULE_FILES = [
    "ENG_Module1_Scrum.docx",
    "ENG_Module2_Scrum_Roles.docx",
    ...
]
```

**After:**
```python
# Auto-discovers ALL .docx files
def get_module_files() -> List[str]:
    """Discover all .docx files in reference path."""
    return [f.name for f in reference_path.glob("*.docx")]

MODULE_FILES = get_module_files()  # Dynamic!
```

**Benefit:** Drop any `.docx` files in `REFERENCE QUESTIONS AND MATERIALS/` folder and they're automatically available!

### 4. **Course-Agnostic Prompts** 💬

**Before:**
```python
"You are a friendly Scrum Master tutor helping beginners learn Scrum..."
```

**After:**
```python
"You are a friendly learning tutor helping beginners master new concepts..."
```

**All prompts now:**
- ✅ Work for ANY subject (Scrum, PMP, Agile, Java, Python, etc.)
- ✅ No subject-specific terminology
- ✅ Adapt dynamically to course content

### 5. **Intelligent Fallback Suggestions** 🤖

**Before:**
```python
# Hardcoded
follow_up_suggestions = [
    "What is Scrum?",
    "What are the Scrum roles?",
    "How does a Sprint work?"
]
```

**After:**
```python
# Generated from actual course content
def _get_fallback_suggestions(program_id, skill_level):
    # Queries vector store for sample chunks
    # Extracts topics dynamically
    # Generates questions like:
    #   "What is {topic from chunk}?"
    #   "Tell me about {module title}"
```

**Result:** Suggestions are always relevant to the actual course materials!

### 6. **Program Filtering in Vector Search** 🔍

**New Feature:**
```python
vector_store.search(
    query="What is iteration?",
    top_k=3,
    skill_level="beginner",
    program_filter="scrum-master"  # ← Only search Scrum materials
)
```

**Benefit:** Multiple courses can coexist in same vector database, filtered at query time!

---

## 📁 Updated File Structure

```
ai/
├── data/
│   ├── courses_config.json        # ← NEW: Multi-course configuration
│   ├── documents/                 # Processed chunks
│   └── vector_store/              # FAISS index (multi-course)
├── app/
│   ├── config.py                  # ✅ Dynamic module loading
│   ├── services/
│   │   ├── rag_chain.py           # ✅ Program filtering support
│   │   ├── vector_store.py        # ✅ Program filter parameter
│   │   └── prompt_templates.py   # ✅ Course-agnostic templates
│   └── api/routes/
│       ├── chat.py                # ✅ Handles program_id
│       └── guided.py              # ✅ Dynamic module listing
```

---

## 🔧 New Configuration Methods

### `settings.get_module_metadata(module_number, program_id)`
```python
# Get metadata for any module from any course
meta = settings.get_module_metadata(
    module_number=1,
    program_id="scrum-master"
)
# Returns: {"title": "Introduction to Scrum", "topics": [...], ...}
```

### `settings.list_available_modules(program_id)`
```python
# List all modules for a specific course
modules = settings.list_available_modules(program_id="scrum-master")
# Returns: [{module1}, {module2}, ...]
```

### `vector_store.search(..., program_filter="course-id")`
```python
# Search only within specific course materials
chunks = vector_store.search(
    query="key concepts",
    program_filter="scrum-master"
)
```

---

## 🎬 How to Add a New Course

### Step 1: Add Course Documents
```powershell
# Copy course materials to reference folder
Copy-Item "path\to\course\*.docx" -Destination "REFERENCE QUESTIONS AND MATERIALS\"
```

### Step 2: Update courses_config.json
```json
{
  "your-new-course": {
    "name": "Your New Course Title",
    "description": "Course description",
    "modules": {
      "1": {
        "module_number": 1,
        "title": "Module 1 Title",
        "topics": ["topic1", "topic2"],
        "difficulty": "beginner",
        "document": "Module1.docx"
      }
    }
  }
}
```

### Step 3: Rebuild Vector Index
```powershell
# Process new documents
python -m app.services.document_processor

# Rebuild FAISS index
python -m app.services.vector_store
```

### Step 4: Use in Frontend
```javascript
// Call API with new program_id
const response = await fetch('/api/v1/chat/', {
  method: 'POST',
  body: JSON.stringify({
    message: "Your question",
    skill_level: "beginner",
    session_id: sessionId,
    program_id: "your-new-course"  // ← New course ID
  })
});
```

**That's it!** ✨ No code changes needed!

---

## 🚨 Breaking Changes (None for Existing Users!)

**Good news:** The system is **backward compatible**!

- If `program_id` is not provided → searches ALL courses
- If `courses_config.json` doesn't exist → falls back to `MODULE_METADATA`
- Existing Scrum course works exactly as before

---

## 📊 API Endpoint Updates

### Chat Endpoint `/api/v1/chat/`
**New optional parameter:**
```json
{
  "message": "...",
  "skill_level": "...",
  "session_id": "...",
  "program_id": "scrum-master"  // ← Optional course filter
}
```

### Guided Learning `/api/v1/guided/question`
**New optional parameter:**
```json
{
  "module_number": 1,
  "skill_level": "beginner",
  "session_id": "...",
  "program_id": "scrum-master"  // ← Optional course filter
}
```

### List Modules `/api/v1/guided/modules`
**New optional query parameter:**
```
GET /api/v1/guided/modules?program_id=scrum-master
```

**Response now includes:**
```json
{
  "modules": [...],
  "total": 6,
  "program_id": "scrum-master"
}
```

---

## ✨ Benefits of Dynamic Architecture

### 1. **Scalability** 📈
- Add unlimited courses without code changes
- Each course maintains separate identity
- Vector store supports all courses simultaneously

### 2. **Maintainability** 🔧
- Configuration lives in JSON files, not code
- Non-developers can add courses
- Easy to update module metadata

### 3. **Flexibility** 🎨
- Different courses can have different:
  - Module structures
  - Topic taxonomies
  - Difficulty progressions
- Frontend controls which course to query

### 4. **Multi-Tenancy Ready** 🏢
- One backend serves multiple courses
- Proper filtering prevents cross-contamination
- Easy to add course-specific features later

### 5. **Future-Proof** 🔮
- Ready for database-backed course management
- Can integrate with CMS systems
- Supports A/B testing different course structures

---

## 🧪 Testing the Dynamic System

### Test 1: Auto-Discovery
```powershell
# Add a new .docx file to REFERENCE QUESTIONS AND MATERIALS/
Copy-Item "NewCourse.docx" -Destination "REFERENCE QUESTIONS AND MATERIALS\"

# Restart server - file is automatically discovered!
```

### Test 2: Multi-Course Queries
```powershell
# Query Scrum course
curl -X POST http://localhost:8001/api/v1/chat/ `
  -d '{"message":"What is Sprint?","skill_level":"beginner","session_id":"test","program_id":"scrum-master"}'

# Query different course (if added)
curl -X POST http://localhost:8001/api/v1/chat/ `
  -d '{"message":"What is PMBOK?","skill_level":"beginner","session_id":"test","program_id":"pmp-certification"}'
```

### Test 3: Dynamic Suggestions
```powershell
# Empty message returns suggestions from actual course content
curl -X POST http://localhost:8001/api/v1/chat/ `
  -d '{"message":"","skill_level":"beginner","session_id":"test"}'
```

---

## 🎓 Example: Adding a Python Course

### 1. Create Python Course Materials
```
REFERENCE QUESTIONS AND MATERIALS/
├── Python_Module1_Basics.docx
├── Python_Module2_DataTypes.docx
├── Python_Module3_Functions.docx
└── Python_Module4_OOP.docx
```

### 2. Add to courses_config.json
```json
{
  "python-fundamentals": {
    "name": "Python Programming Fundamentals",
    "description": "Learn Python from scratch",
    "modules": {
      "1": {
        "module_number": 1,
        "title": "Python Basics",
        "topics": ["variables", "data types", "operators"],
        "difficulty": "beginner",
        "document": "Python_Module1_Basics.docx"
      },
      "2": {
        "module_number": 2,
        "title": "Data Types",
        "topics": ["lists", "dictionaries", "tuples", "sets"],
        "difficulty": "beginner",
        "document": "Python_Module2_DataTypes.docx"
      }
    }
  }
}
```

### 3. Process & Index
```powershell
python -m app.services.document_processor
python -m app.services.vector_store
```

### 4. Query from Frontend
```javascript
const response = await fetch('/api/v1/chat/', {
  method: 'POST',
  body: JSON.stringify({
    message: "What are Python data types?",
    skill_level: "beginner",
    session_id: userSession,
    program_id: "python-fundamentals"
  })
});
```

**Output:**
- AI responses use Python course materials only
- Suggestions based on Python topics
- No Scrum content leaks into responses!

---

## 📈 Performance Considerations

### Vector Store Efficiency
- ✅ Single FAISS index for all courses
- ✅ Filtering happens at query time (fast)
- ✅ No need for separate databases per course

### Token Optimization
- ✅ Dynamic suggestions avoid unnecessary API calls
- ✅ Fallback suggestions cached from vector store
- ✅ Relevance filtering reduces token waste

### Scalability Limits
- **Up to 1M chunks:** Single FAISS index performs well
- **10+ courses:** Consider partitioning strategy
- **Real-time updates:** May need index rebuilding queue

---

## 🔒 Data Isolation

**Each course maintains:**
- ✅ Separate `program_id` in metadata
- ✅ Filtered search results
- ✅ Independent module numbering

**Cross-course contamination prevented by:**
1. `program_filter` in vector search
2. Dynamic metadata loading per course
3. Session tracking with program_id

---

## 🚀 Next Steps for Production

### 1. Database Integration
Replace `courses_config.json` with database:
```python
# Future: Load from PostgreSQL
courses = db.query("SELECT * FROM courses WHERE active=true")
```

### 2. Admin UI
Build course management interface:
- Upload course documents via web form
- Edit module metadata
- Trigger index rebuilds
- View analytics per course

### 3. Advanced Features
- **Per-course branding:** Custom colors, logos, terminology
- **Access control:** Course enrollment, payment gates
- **Analytics:** Track popular topics per course
- **Recommendations:** Cross-course suggestions

---

## ✅ Summary

**Your AI Coach is now:**
- ✅ Fully dynamic - no hardcoded courses
- ✅ Multi-course ready - supports unlimited programs
- ✅ Auto-discovering - finds new documents automatically
- ✅ Course-agnostic - works for any subject
- ✅ Backward compatible - existing Scrum course still works
- ✅ Scalable - one backend serves all courses
- ✅ Maintainable - config in JSON, not code

**To add a new course:**
1. Drop `.docx` files in reference folder
2. Add entry to `courses_config.json`
3. Run document processor
4. Rebuild vector index
5. Query with `program_id`

**No code changes required!** 🎉
