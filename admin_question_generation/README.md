# Admin Question Generation Module

Extracts quiz questions from DOCX and PDF documents and formats them for the Roumsi Learning Platform.

## Features

- ✅ Extract quiz questions from DOCX files
- ✅ Extract quiz questions from PDF files
- ✅ Download files from URLs
- ✅ Support local file paths
- ✅ Parse multiple question formats
- ✅ Detect answer options (a, b, c, d, e)
- ✅ Identify correct answers
- ✅ Format output for platform API

## API Endpoints

### 1. Extract Quizzes (Simple)
**POST** `/api/v1/admin/quiz/extract`

Returns just the quiz array (as requested).

**Request:**
```json
{
  "filePaths": [
    "https://www.example.com/file1.docx",
    "https://www.example.com/file2.pdf",
    "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
  ]
}
```

**Response:**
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
  },
  {
    "question": "What is a Sprint?",
    "ans": {
      "a": "A meeting",
      "b": "A time-box",
      "c": "A role",
      "d": "An artifact"
    },
    "correct_ans": "b"
  }
]
```

### 2. Extract Quizzes (Detailed)
**POST** `/api/v1/admin/quiz/extract-detailed`

Returns quiz array plus metadata (total questions, files processed, errors).

**Response:**
```json
{
  "quizzes": [ /* same as above */ ],
  "total_questions": 25,
  "files_processed": 3,
  "errors": []
}
```

### 3. Test Endpoint
**GET** `/api/v1/admin/quiz/test`

Check if module is loaded correctly.

## Supported Document Formats

### Expected Quiz Format in Documents

```
Question 1: What is Scrum?
a) A framework for managing complex projects
b) A methodology
c) A tool
d) A process
Correct answer: a

Question 2: What is a Sprint?
a. A meeting
b. A time-box for completing work
c. A role in Scrum
d. An artifact
Answer: b

3. What are the Scrum values?
a - Commitment
b - Courage
c - Focus
d - All of the above
**d**
```

**Supported patterns:**
- Question numbering: `Question 1:`, `Q1.`, `1.`
- Answer options: `a)`, `a.`, `a:`, `a -`
- Correct answer: `Correct answer: a`, `Answer: a`, `**a**`, `(a)`

## Usage

### From Frontend/Backend
```javascript
// POST to extract endpoint
const response = await fetch('http://10.10.7.82:8008/api/v1/admin/quiz/extract', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    filePaths: [
      'https://example.com/quiz.docx',
      '../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx'
    ]
  })
});

const quizzes = await response.json();
console.log(quizzes);
```

### From Python
```python
import requests

response = requests.post(
    'http://10.10.7.82:8008/api/v1/admin/quiz/extract',
    json={
        'filePaths': [
            'https://example.com/quiz.docx',
            '../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx'
        ]
    }
)

quizzes = response.json()
print(f"Extracted {len(quizzes)} questions")
```

### Using curl
```bash
curl -X POST http://10.10.7.82:8008/api/v1/admin/quiz/extract \
  -H "Content-Type: application/json" \
  -d '{
    "filePaths": [
      "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
    ]
  }'
```

## Dependencies

```
python-docx>=0.8.11
PyPDF2>=3.0.0
requests>=2.31.0
```

These are already in `requirements.txt`.

## Testing

### Test with local file
```bash
curl -X POST http://localhost:8008/api/v1/admin/quiz/extract \
  -H "Content-Type: application/json" \
  -d '{
    "filePaths": [
      "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
    ]
  }'
```

### Test with URL
```bash
curl -X POST http://localhost:8008/api/v1/admin/quiz/extract \
  -H "Content-Type: application/json" \
  -d '{
    "filePaths": [
      "https://example.com/quiz.docx"
    ]
  }'
```

## Error Handling

- **400 Bad Request**: No file paths provided
- **404 Not Found**: No quizzes found in files
- **500 Internal Server Error**: File download failed, parsing error, etc.

Errors are logged and returned in the response (detailed endpoint only).

## File Structure

```
admin_question_generation/
├── __init__.py          # Module initialization
├── models.py            # Pydantic models (request/response schemas)
├── extractor.py         # Quiz extraction logic
├── routes.py            # FastAPI routes
└── README.md           # This file
```

## How It Works

1. **Download/Read**: Fetches file from URL or reads local path
2. **Extract Text**: Uses `python-docx` for DOCX, `PyPDF2` for PDF
3. **Split into Blocks**: Splits document by question numbers
4. **Parse Each Block**:
   - Extract question text (ends with `?`)
   - Extract answer options (`a)`, `b)`, etc.)
   - Extract correct answer (`Correct answer: a`)
5. **Format Output**: Returns array in specified format

## Limitations

- Requires questions to end with `?`
- Requires options to be labeled `a`, `b`, `c`, `d`, or `e`
- Works best with structured quiz documents
- May miss questions with non-standard formatting

## Future Enhancements

- AI-powered extraction for unstructured documents
- Support for more file formats (TXT, MD)
- Question validation and deduplication
- Batch processing with progress tracking
- Export to CSV/JSON files
