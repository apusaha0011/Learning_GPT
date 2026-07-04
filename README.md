# LearningGPT AI Service

AI-powered learning assistant with RAG (Retrieval-Augmented Generation) capabilities.

## Features

- Course-based document processing and indexing
- Semantic search using FAISS vector store
- Chat API with context-aware responses
- Guided learning and answer evaluation
- Admin question generation from documents

## Quick Start (Local Docker)

1. **Set environment variables:**
   ```
   cp .env.production.example .env
   # Edit .env with your OPENAI_API_KEY
   ```

2. **Build and run:**
   ```bash
   docker-compose up -d --build
   ```

3. **Check health:**
   ```bash
   curl http://localhost:8008/health
   ```

4. **Access API docs:**
   Open http://localhost:8008/docs

## DigitalOcean Deployment

### Option 1: App Platform (Recommended)

1. **Push to Container Registry:**
   ```bash
   # Install doctl CLI
   doctl auth init
   doctl registry login
   
   # Build and push
   docker build -t registry.digitalocean.com/your-registry/learninggpt-ai:latest .
   docker push registry.digitalocean.com/your-registry/learninggpt-ai:latest
   ```

2. **Create App Platform app:**
   - Go to DigitalOcean App Platform
   - Select your container image
   - Set environment variables (OPENAI_API_KEY, etc.)
   - Add a managed database volume for /app/data
   - Deploy

### Option 2: Droplet with Docker

1. **Create Droplet:**
   - Choose Docker image from Marketplace
   - Minimum: 2GB RAM, 1 vCPU (for embeddings)
   - Recommended: 4GB RAM, 2 vCPU

2. **Create Block Storage Volume:**
   ```bash
   # On the droplet
   sudo mkdir -p /mnt/ai_data
   # Mount your DO volume to /mnt/ai_data
   ```

3. **Deploy:**
   ```bash
   # SSH into droplet
   ssh root@your-droplet-ip
   
   # Clone or copy your code
   git clone your-repo
   cd learninggpt_ai
   
   # Create .env
   cp .env.production.example .env
   nano .env  # Add your OPENAI_API_KEY
   
   # Run with volume mount
   docker run -d \
     --name learninggpt-ai \
     -p 8008:8008 \
     --env-file .env \
     -v /mnt/ai_data/vector_store:/app/data/vector_store \
     -v /mnt/ai_data/documents:/app/data/documents \
     --restart unless-stopped \
     registry.digitalocean.com/your-registry/learninggpt-ai:latest
   ```

4. **Setup Nginx (optional):**
   ```bash
   sudo apt install nginx
   # Configure reverse proxy to localhost:8008
   ```

## API Endpoints

### Health
- `GET /health` - Health check

### Chat
- `POST /api/v1/chat/` - Chat with AI coach
- `POST /api/v1/chat/evaluate` - Evaluate student answer

### Admin (Course Management)
- `POST /api/v1/admin/course/process-documents` - Index course documents
- `GET /api/v1/admin/course/{course_id}/status` - Get course index status
- `GET /api/v1/admin/courses` - List all indexed courses
- `DELETE /api/v1/admin/course/{course_id}` - Delete course index

### Guided Learning
- `POST /api/v1/guided/question` - Generate guided question
- `POST /api/v1/guided/answer` - Submit and evaluate answer

## Vector Store

FAISS indexes are stored at `VECTOR_STORE_PATH` (default: `/app/data/vector_store`).

Each course has its own subfolder:
```
/app/data/vector_store/
  course_id_1/
    faiss_index.bin
    metadata.json
  course_id_2/
    faiss_index.bin
    metadata.json
```

**Important:** Mount this as a persistent volume to preserve indexes across container restarts.

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| OPENAI_API_KEY | Yes | - | OpenAI API key |
| PORT | No | 8008 | Server port |
| VECTOR_STORE_PATH | No | /app/data/vector_store | FAISS index storage |
| CORS_ORIGINS | No | * | Allowed CORS origins |
| LOG_LEVEL | No | INFO | Logging level |

## Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn app.main:app --reload --host 0.0.0.0 --port 8008
```
