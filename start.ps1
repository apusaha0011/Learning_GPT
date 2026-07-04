# AI Coach Startup Script for Windows PowerShell

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Roumsi AI Coach - Startup Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if in ai directory
$currentDir = Split-Path -Leaf (Get-Location)
if ($currentDir -ne "ai") {
    Write-Host "ERROR: Please run this script from the 'ai' directory" -ForegroundColor Red
    Write-Host "Current directory: $currentDir" -ForegroundColor Yellow
    Write-Host "Run: cd ai" -ForegroundColor Green
    exit 1
}

# Check if venv exists
if (!(Test-Path "venv")) {
    Write-Host "ERROR: Virtual environment not found!" -ForegroundColor Red
    Write-Host "Please create venv first:" -ForegroundColor Yellow
    Write-Host "  python -m venv venv" -ForegroundColor Green
    exit 1
}

# Activate venv
Write-Host "[1/4] Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Check if .env exists
if (!(Test-Path ".env")) {
    Write-Host "WARNING: .env file not found!" -ForegroundColor Red
    Write-Host "Please create .env with your OpenAI API key" -ForegroundColor Yellow
    Write-Host "See .env.example for template" -ForegroundColor Green
    exit 1
}

# Check if vector store exists
Write-Host "[2/4] Checking vector database..." -ForegroundColor Yellow
if (!(Test-Path "data\vector_store\faiss_index.bin")) {
    Write-Host "Vector database not found. Building now..." -ForegroundColor Yellow
    Write-Host "This will take 30-60 seconds..." -ForegroundColor Cyan
    
    Write-Host "  Processing documents..." -ForegroundColor Cyan
    python -m app.services.document_processor
    
    Write-Host "  Building FAISS index..." -ForegroundColor Cyan
    python -m app.services.vector_store
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to build vector database" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "  ✓ Vector database built successfully!" -ForegroundColor Green
} else {
    Write-Host "  ✓ Vector database found" -ForegroundColor Green
}

Write-Host "[3/4] Checking dependencies..." -ForegroundColor Yellow
python -c "import fastapi, openai, faiss" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Missing dependencies!" -ForegroundColor Red
    Write-Host "Run: pip install -r requirements.txt" -ForegroundColor Green
    exit 1
}
Write-Host "  ✓ Dependencies OK" -ForegroundColor Green

Write-Host "[4/4] Starting server..." -ForegroundColor Yellow
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Server starting on port 8001" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "API Documentation: " -NoNewline -ForegroundColor Cyan
Write-Host "http://localhost:8005/api/docs" -ForegroundColor White
Write-Host "Health Check:      " -NoNewline -ForegroundColor Cyan
Write-Host "http://localhost:8005/health" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Start server
uvicorn app.main:app --reload --port 8005
