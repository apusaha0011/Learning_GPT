# LearningGPT AI Coach

LearningGPT AI Coach is a FastAPI-based backend for AI-powered learning and tutoring. It combines retrieval-augmented generation (RAG), course-aware document indexing, and guided learning workflows to provide contextual answers, answer evaluation, and structured learning experiences.

## Project Analysis

This repository is a backend service rather than a full frontend application. The core idea is to let users interact with an AI coach that can:

- answer course-related questions using indexed course documents,
- evaluate user answers against expected topics and course context,
- generate guided learning questions for each module,
- manage and rebuild vector indexes for one or more courses,
- extract quiz questions from DOCX/PDF materials for downstream use.

### Architecture at a Glance

- FastAPI application entry point: [app/main.py](app/main.py)
- API routes for chat, guided learning, admin, and health: [app/api/routes](app/api/routes)
- Application configuration and environment settings: [app/config.py](app/config.py)
- RAG and vector store logic: [app/services](app/services)
- Quiz and document extraction utilities: [admin_question_generation](admin_question_generation)

### Main Capabilities

- Free chat mode with course-specific context
- Guided learning mode with module-based question generation
- Answer evaluation with feedback and scoring
- Persistent FAISS-based vector search
- Course document ingestion and vector index management
- Docker-based deployment

## Tech Stack

- Python 3.10+
- FastAPI + Uvicorn
- Pydantic + Pydantic Settings
- OpenAI / LangChain
- FAISS + sentence-transformers
- python-docx + pypdf
- Docker Compose

## Prerequisites

Before running the project, make sure you have:

- Python 3.10 or newer
- An OpenAI API key
- Optional: Docker and Docker Compose for containerized deployment

## Installation

1. Clone the repository
   ```bash
   git clone https://github.com/apusaha0011/Learning_GPT.git
   cd Learning_GPT
   ```

2. Create a virtual environment
   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # On Windows
   # source .venv/bin/activate  # On macOS/Linux
   ```

3. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables
   ```bash
   copy .env.example .env
   ```

   Then update [.env](.env) with your values, especially:
   - OPENAI_API_KEY
   - SESSION_SECRET_KEY
   - CORS_ORIGINS (optional)

## Running Locally

Start the API with:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8008
```

Then open:

- API docs: http://localhost:8008/api/docs
- Health check: http://localhost:8008/health

## Running with Docker

```bash
docker compose up -d --build
```

The service will be available at:

- http://localhost:8008/health
- http://localhost:8008/api/docs

## Key API Endpoints

### Health
- GET /health

### Chat
- POST /api/v1/chat/
- POST /api/v1/chat/evaluate

### Guided Learning
- POST /api/v1/guided/question
- POST /api/v1/guided/answer

### Admin
- POST /api/v1/admin/rebuild-index
- GET /api/v1/admin/status
- POST /api/v1/admin/process-documents
- POST /api/v1/admin/course/process-documents
- GET /api/v1/admin/course/{course_id}/status

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| OPENAI_API_KEY | Yes | OpenAI API credential used by the LLM and embeddings |
| SESSION_SECRET_KEY | Yes | Secret key for session-based behavior |
| VECTOR_STORE_PATH | No | Location for FAISS vector store files |
| CORS_ORIGINS | No | Allowed frontend origins |
| LOG_LEVEL | No | Logging level |
| API_PORT | No | Port used by the API server |

## Project Structure

```text
app/
  api/routes/        # FastAPI routers
  services/          # RAG, document processing, vector stores
  models/            # Pydantic request/response models
  utils/             # Logging, validation, OpenAI helpers
admin_question_generation/
  # Quiz extraction and document parsing utilities
```

## Notes

- The application uses a FAISS vector store and expects course materials to be indexed before chat and guided learning requests can return strong results.
- For production deployments, persist the vector store and document directories so indexes survive container restarts.
- The repository also includes test scripts and helper modules for document processing and extraction experiments.

## License

This project is intended for internal or educational use unless otherwise specified by the repository owner.
