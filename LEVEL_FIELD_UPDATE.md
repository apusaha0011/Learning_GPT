# ✅ Question Extractors Updated - Level Field Added

## 🎯 What Was Changed

Added **"Level"** field support to all question extractors. Now extracts difficulty level (Beginner, Intermediate, or Advanced) from quiz documents.

---

## 📋 Updated Components

### 1. **Models** (`admin_question_generation/models.py`)

All three question models now include the `level` field:

#### QuizQuestion (A/B/C/D format)
```python
level: str = Field(
    default="Beginner",
    pattern="^(Beginner|Intermediate|Advanced)$",
    description="Difficulty level: Beginner, Intermediate, or Advanced"
)
```

#### MultiChoiceQuestion (Multiple answers [2, 4])
```python
level: str = Field(
    default="Beginner",
    pattern="^(Beginner|Intermediate|Advanced)$",
    description="Difficulty level: Beginner, Intermediate, or Advanced"
)
```

#### ShortAnswerQuestion
```python
level: str = Field(
    default="Beginner",
    pattern="^(Beginner|Intermediate|Advanced)$",
    description="Difficulty level: Beginner, Intermediate, or Advanced"
)
```

**Default value:** `"Beginner"` if not specified in document  
**Validation:** Must be one of: Beginner, Intermediate, or Advanced

---

### 2. **Regular Quiz Extractor** (`admin_question_generation/extractor.py`)

**Updated:** `extract_question_and_options()` method

**Now parses:**
- `Correct Answer: C` (already supported)
- `Level: Beginner` ✨ NEW

**Example input format:**
```
1. What is the capital city of France?
   A) London
   B) Berlin
   C) Paris *
   D) Madrid
   Correct Answer: C
   Level: Beginner
```

**Output:**
```json
{
  "question": "What is the capital city of France?",
  "ans": {
    "a": "London",
    "b": "Berlin",
    "c": "Paris",
    "d": "Madrid"
  },
  "correct_ans": "c",
  "level": "Beginner"
}
```

---

### 3. **Multi-Choice Extractor** (`admin_question_generation/multichoice_extractor.py`)

**Updated:** `parse_question_block()` method

**Now parses:**
- `Answer: [2, 4]` (already supported)
- `Level: Intermediate` ✨ NEW

**Example input format:**
```
Q1. What is your favorite color?
Options:
1. Red
2. Blue
3. Green
4. Yellow
Answer: [2, 4]
Level: Beginner
```

**Output:**
```json
{
  "question": "What is your favorite color?",
  "options": {
    "1": "Red",
    "2": "Blue",
    "3": "Green",
    "4": "Yellow"
  },
  "correct_answers": [2, 4],
  "level": "Beginner"
}
```

---

## 📝 Supported Document Formats

### Format 1: Regular Quiz (A/B/C/D with *)

```
1. What is the capital city of France?
   A) London
   B) Berlin
   C) Paris *
   D) Madrid
   Correct Answer: C
   Level: Beginner

2. Which planet is known as the Red Planet?
   A) Venus
   B) Mars *
   C) Jupiter
   D) Saturn
   Correct Answer: B
   Level: Beginner
```

### Format 2: Multi-Choice ([2, 4])

```
Q1. What is your favorite color?
Options:
1. Red
2. Blue
3. Green
4. Yellow
Answer: [2, 4]
Level: Beginner

Q2. Which city do you live in?
Options:
1. New York
2. Los Angeles
3. Chicago
4. San Francisco
Answer: [1, 3]
Level: Intermediate
```

---

## 🎚️ Level Values

| Level | Description |
|-------|-------------|
| **Beginner** | Easy questions, basic concepts |
| **Intermediate** | Moderate difficulty, practical knowledge |
| **Advanced** | Complex questions, expert knowledge |

**Default:** If no `Level:` line is found in the document, defaults to `"Beginner"`

---

## ✅ API Response Examples

### POST `/api/v1/admin/quiz/extract`

**Response with levels:**
```json
{
  "quizzes": [
    {
      "question": "What is the capital city of France?",
      "ans": {
        "a": "London",
        "b": "Berlin",
        "c": "Paris",
        "d": "Madrid"
      },
      "correct_ans": "c",
      "level": "Beginner"
    },
    {
      "question": "In which year did the Titanic sink?",
      "ans": {
        "a": "1905",
        "b": "1912",
        "c": "1920",
        "d": "1898"
      },
      "correct_ans": "b",
      "level": "Advanced"
    }
  ],
  "total_questions": 2,
  "files_processed": 1,
  "errors": []
}
```

### POST `/api/v1/admin/quiz/extract-multichoice`

**Response with levels:**
```json
{
  "questions": [
    {
      "question": "What is your favorite color?",
      "options": {
        "1": "Red",
        "2": "Blue",
        "3": "Green",
        "4": "Yellow"
      },
      "correct_answers": [2, 4],
      "level": "Beginner"
    },
    {
      "question": "Which sport do you enjoy watching?",
      "options": {
        "1": "Football",
        "2": "Basketball",
        "3": "Tennis",
        "4": "Baseball"
      },
      "correct_answers": [1, 2],
      "level": "Advanced"
    }
  ],
  "total_questions": 2,
  "files_processed": 1,
  "errors": []
}
```

---

## 🔍 Implementation Details

### Regular Quiz Extractor
- Added `level = "Beginner"` variable initialization
- Added regex pattern: `r'^Level:\s*(Beginner|Intermediate|Advanced)$'`
- Case-insensitive matching with `.capitalize()` for consistency
- Returns `level` in the question dict

### Multi-Choice Extractor
- Added `level = "Beginner"` in `parse_question_block()`
- Added `if line_lower.startswith('level:')` check
- Validates level is one of the three valid values
- Includes `level` in returned question dict

### Models
- All three models updated with `level` field
- Pattern validation ensures only valid values
- Default value `"Beginner"` prevents errors
- Updated examples in Config classes

---

## ✅ Backward Compatibility

**Old documents without "Level:" line:**
- ✅ Still work perfectly
- ✅ Automatically default to `"Beginner"`
- ✅ No breaking changes

**New documents with "Level:" line:**
- ✅ Extracts level correctly
- ✅ Validates against allowed values
- ✅ Case-insensitive parsing

---

## 🧪 Testing

Upload a document with this format:

```
Q1. Test question?
Options:
1. Option A
2. Option B
3. Option C
Answer: [1, 3]
Level: Advanced
```

**Expected result:**
```json
{
  "question": "Test question?",
  "options": {
    "1": "Option A",
    "2": "Option B",
    "3": "Option C"
  },
  "correct_answers": [1, 3],
  "level": "Advanced"
}
```

---

## 📊 Files Modified

✅ `admin_question_generation/models.py` - Added `level` field to 3 models  
✅ `admin_question_generation/extractor.py` - Added level parsing logic  
✅ `admin_question_generation/multichoice_extractor.py` - Added level parsing logic

---

## 🎉 Status

**All extractors now support the Level field!**

- ✅ Regular quiz extractor (A/B/C/D)
- ✅ Multi-choice extractor ([2, 4])
- ✅ Short answer extractor (has level field in model)
- ✅ No errors found
- ✅ Backward compatible
- ✅ Server will auto-reload

---

**Created**: January 22, 2026  
**Changes**: Simple addition - no breaking changes  
**Ready to use**: ✅ Yes
