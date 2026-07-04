# Quick Start - Admin Quiz Extraction

## Start Server

```powershell
cd "c:\Users\akton\ALL PROJECTS\AK PROJECTS\edits\Roumsi Backend\ai"
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 10.10.7.82 --port 8008 --reload
```

## Test with Swagger UI

1. Open browser: **http://10.10.7.82:8008/api/docs**
2. Find **"admin-quiz"** section
3. Click **POST /api/v1/admin/quiz/extract**
4. Click **"Try it out"**
5. Enter:
```json
{
  "filePaths": [
    "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
  ]
}
```
6. Click **"Execute"**
7. See extracted quizzes in response!

## Test with PowerShell

```powershell
curl -X POST http://10.10.7.82:8008/api/v1/admin/quiz/extract `
  -H "Content-Type: application/json" `
  -d '{
    "filePaths": [
      "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
    ]
  }'
```

## Test with Python Script

```powershell
cd admin_question_generation
python test_extraction.py
```

This will extract quizzes and save to `extracted_quizzes.json`.

## Use in Frontend

```javascript
// Extract quizzes from URLs
const response = await fetch('http://10.10.7.82:8008/api/v1/admin/quiz/extract', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    filePaths: [
      'https://www.example.com/quiz1.docx',
      'https://www.example.com/quiz2.pdf'
    ]
  })
});

const quizzes = await response.json();
console.log(`Extracted ${quizzes.length} questions`);

// Now send to your main backend to save
await fetch('http://your-backend.com/api/quizzes', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(quizzes)
});
```

## Expected Response Format

```json
[
  {
    "question": "What is Scrum?",
    "ans": {
      "a": "A framework",
      "b": "A methodology",
      "c": "A tool",
      "d": "A process"
    },
    "correct_ans": "a"
  }
]
```

## Endpoints

- **POST /api/v1/admin/quiz/extract** - Extract quizzes (returns array)
- **POST /api/v1/admin/quiz/extract-detailed** - Extract with metadata
- **GET /api/v1/admin/quiz/test** - Test if module loaded

## That's it! 🎉

Server is ready to extract quiz questions from your DOCX/PDF files!
