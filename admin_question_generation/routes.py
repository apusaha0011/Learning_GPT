"""
API routes for admin quiz extraction.
"""

from typing import List
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from admin_question_generation.models import (
    ExtractQuizzesRequest,
    ExtractQuizzesResponse,
    QuizQuestion,
    ShortAnswerQuestion,
    ExtractShortAnswersRequest,
    ExtractShortAnswersResponse,
    MultiChoiceQuestion,
    ExtractMultiChoiceRequest,
    ExtractMultiChoiceResponse
)
from admin_question_generation.extractor import quiz_extractor
from admin_question_generation.short_answer_extractor import short_answer_extractor
from admin_question_generation.multichoice_extractor import multichoice_extractor
from app.utils.logger import logger


router = APIRouter(prefix="/admin/quiz", tags=["admin-quiz"])


@router.post("/extract", response_model=List[QuizQuestion])
async def extract_quizzes(request: ExtractQuizzesRequest) -> List[QuizQuestion]:
    """
    Extract quiz questions from documents (DOCX, PDF).
    
    **Workflow:**
    1. Download files from provided URLs (or read local paths)
    2. Extract text from DOCX/PDF
    3. Parse quiz questions, options, and correct answers
    4. Return formatted quiz array
    
    **Supports:**
    - DOCX files (.docx)
    - PDF files (.pdf)
    - HTTP/HTTPS URLs
    - Local file paths
    
    **Expected Document Format:**
    ```
    Question 1: What is Scrum?
    a) A framework
    b) A methodology
    c) A tool
    d) A process
    Correct answer: a
    
    Question 2: What is a Sprint?
    a) A meeting
    b) A time-box
    c) A role
    d) An artifact
    Correct answer: b
    ```
    
    **Example Request:**
    ```json
    {
        "filePaths": [
            "https://www.example.com/quiz1.docx",
            "https://www.example.com/quiz2.pdf",
            "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
        ]
    }
    ```
    
    **Example Response:**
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
    """
    try:
        logger.info(f"Quiz extraction request for {len(request.filePaths)} files")
        
        # Validate file paths
        if not request.filePaths:
            raise HTTPException(
                status_code=400,
                detail="No file paths provided"
            )
        
        # Extract quizzes
        result = quiz_extractor.extract_quizzes_from_files(request.filePaths)
        
        # Log results
        logger.info(f"Extracted {result['total_questions']} questions from {result['files_processed']} files")
        
        if result['errors']:
            logger.warning(f"Errors encountered: {result['errors']}")
        
        # Return just the quiz array as requested
        if not result['quizzes']:
            raise HTTPException(
                status_code=404,
                detail=f"No quizzes found in provided files. Errors: {result['errors']}"
            )
        
        return result['quizzes']
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Quiz extraction error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract quizzes: {str(e)}"
        )


@router.post("/extract-detailed", response_model=ExtractQuizzesResponse)
async def extract_quizzes_detailed(request: ExtractQuizzesRequest) -> ExtractQuizzesResponse:
    """
    Extract quiz questions with detailed metadata.
    
    Same as `/extract` but returns additional information:
    - Total questions count
    - Files processed count
    - List of errors encountered
    
    **Use this endpoint if you need:**
    - Error reporting
    - Processing statistics
    - Debugging information
    """
    try:
        logger.info(f"Detailed quiz extraction request for {len(request.filePaths)} files")
        
        # Validate file paths
        if not request.filePaths:
            raise HTTPException(
                status_code=400,
                detail="No file paths provided"
            )
        
        # Extract quizzes
        result = quiz_extractor.extract_quizzes_from_files(request.filePaths)
        
        # Log results
        logger.info(f"Extracted {result['total_questions']} questions from {result['files_processed']} files")
        
        if result['errors']:
            logger.warning(f"Errors encountered: {result['errors']}")
        
        return ExtractQuizzesResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Quiz extraction error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract quizzes: {str(e)}"
        )


@router.get("/test")
async def test_endpoint():
    """
    Test endpoint to verify quiz extraction module is loaded.
    """
    return {
        "status": "ok",
        "module": "admin_question_generation",
        "endpoints": {
            "extract": "/api/v1/admin/quiz/extract",
            "extract_detailed": "/api/v1/admin/quiz/extract-detailed",
            "extract_short": "/api/v1/admin/quiz/extract-short",
            "extract_short_detailed": "/api/v1/admin/quiz/extract-short-detailed",
            "extract_multichoice": "/api/v1/admin/quiz/extract-multichoice",
            "extract_multichoice_detailed": "/api/v1/admin/quiz/extract-multichoice-detailed"
        },
        "supported_formats": ["DOCX", "PDF"],
        "example_request": {
            "filePaths": [
                "https://example.com/quiz.docx",
                "../REFERENCE QUESTIONS AND MATERIALS/ENG Quiz_Scrum_Master_Bloc_1.docx"
            ]
        }
    }


# ============================================
# SHORT ANSWER ENDPOINTS
# ============================================

@router.post("/extract-short", response_model=List[ShortAnswerQuestion])
async def extract_short_answers(request: ExtractShortAnswersRequest) -> List[ShortAnswerQuestion]:
    """
    Extract short answer questions from documents (DOCX, PDF).
    
    **Format: Question and text answer (not multiple choice)**
    
    **Expected Document Format:**
    ```
    Question 1) What is your name?
    Answer: Your name is the unique identifier...
    
    Question 2) What is Scrum?
    Answer: Scrum is an agile framework...
    
    Q3. What is a Sprint?
    Ans: A Sprint is a time-boxed iteration...
    ```
    
    **Supports:**
    - DOCX files (.docx)
    - PDF files (.pdf)
    - HTTP/HTTPS URLs
    - Local file paths
    - Multiple question formats (Question N, Q N, numbered)
    - Multiple answer formats (Answer:, Ans:, A:)
    
    **Example Request:**
    ```json
    {
        "filePaths": [
            "https://www.example.com/questions.docx",
            "https://www.example.com/qa.pdf"
        ]
    }
    ```
    
    **Example Response:**
    ```json
    [
        {
            "question": "What is your name?",
            "ans": "Your name is the unique identifier given to you."
        },
        {
            "question": "What is Scrum?",
            "ans": "Scrum is an agile framework for managing complex projects."
        }
    ]
    ```
    """
    try:
        logger.info(f"Extracting short answer questions from {len(request.filePaths)} files")
        
        # Extract questions
        questions, errors = short_answer_extractor.extract_from_files(request.filePaths)
        
        logger.info(f"Extracted {len(questions)} short answer questions from {len(request.filePaths)} files")
        
        if errors:
            logger.warning(f"Errors encountered: {errors}")
        
        if not questions:
            raise HTTPException(
                status_code=404,
                detail="No short answer questions found in the provided files"
            )
        
        return questions
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to extract short answer questions: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract short answer questions: {str(e)}"
        )


@router.post("/extract-short-detailed", response_model=ExtractShortAnswersResponse)
async def extract_short_answers_detailed(request: ExtractShortAnswersRequest) -> ExtractShortAnswersResponse:
    """
    Extract short answer questions with detailed response (includes counts and errors).
    
    Same as `/extract-short` but returns detailed metadata.
    
    **Example Response:**
    ```json
    {
        "questions": [
            {
                "question": "What is your name?",
                "ans": "Your name is the unique identifier..."
            }
        ],
        "total_questions": 1,
        "files_processed": 1,
        "errors": []
    }
    ```
    """
    try:
        logger.info(f"Extracting short answer questions from {len(request.filePaths)} files (detailed)")
        
        # Extract questions
        questions, errors = short_answer_extractor.extract_from_files(request.filePaths)
        
        files_processed = len(request.filePaths) - len(errors)
        
        logger.info(f"Extracted {len(questions)} short answer questions from {files_processed} files")
        
        if errors:
            logger.warning(f"Errors encountered: {errors}")
        
        return ExtractShortAnswersResponse(
            questions=questions,
            total_questions=len(questions),
            files_processed=files_processed,
            errors=errors
        )
        
    except Exception as e:
        logger.error(f"Failed to extract short answer questions: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract short answer questions: {str(e)}"
        )


# ============================================
# MULTI-CHOICE ENDPOINTS (Multiple correct answers)
# ============================================

@router.post("/extract-multichoice", response_model=List[MultiChoiceQuestion])
async def extract_multichoice(request: ExtractMultiChoiceRequest) -> List[MultiChoiceQuestion]:
    """
    Extract multi-choice questions with MULTIPLE correct answers from documents.
    
    **This is for questions where multiple options can be correct (e.g., [2, 4])**
    
    **Expected Document Format:**
    ```
    Q1. What is your favorite color?
    Options:
    1. Red 2. Blue 3. Green 4. Yellow
    Answer:
    [2, 4]
    
    Q2. Which city do you live in?
    Options:
    1. New York 2. Los Angeles 3. Chicago 4. San Francisco
    Answer:
    [1, 3]
    ```
    
    **Supports:**
    - DOCX files (.docx)
    - PDF files (.pdf)
    - HTTP/HTTPS URLs
    - Local file paths
    - Multi-line answer arrays (handles PDF extraction issues)
    
    **Example Request:**
    ```json
    {
        "filePaths": [
            "https://www.example.com/multichoice_quiz.pdf",
            "https://www.example.com/multichoice_quiz.docx"
        ]
    }
    ```
    
    **Example Response:**
    ```json
    [
        {
            "question": "What is your favorite color?",
            "options": {
                "1": "Red",
                "2": "Blue",
                "3": "Green",
                "4": "Yellow"
            },
            "correct_answers": [2, 4]
        },
        {
            "question": "Which city do you live in?",
            "options": {
                "1": "New York",
                "2": "Los Angeles",
                "3": "Chicago",
                "4": "San Francisco"
            },
            "correct_answers": [1, 3]
        }
    ]
    ```
    """
    try:
        logger.info(f"Multi-choice extraction request for {len(request.filePaths)} files")
        
        # Validate file paths
        if not request.filePaths:
            raise HTTPException(
                status_code=400,
                detail="No file paths provided"
            )
        
        # Extract questions
        result = multichoice_extractor.extract_from_files(request.filePaths)
        
        # Log results
        logger.info(f"Extracted {result['total_questions']} multi-choice questions from {result['files_processed']} files")
        
        if result['errors']:
            logger.warning(f"Errors encountered: {result['errors']}")
        
        # Return just the questions array
        if not result['questions']:
            raise HTTPException(
                status_code=404,
                detail=f"No multi-choice questions found in provided files. Errors: {result['errors']}"
            )
        
        return result['questions']
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Multi-choice extraction error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract multi-choice questions: {str(e)}"
        )


@router.post("/extract-multichoice-detailed", response_model=ExtractMultiChoiceResponse)
async def extract_multichoice_detailed(request: ExtractMultiChoiceRequest) -> ExtractMultiChoiceResponse:
    """
    Extract multi-choice questions with detailed metadata.
    
    Same as `/extract-multichoice` but returns additional information:
    - Total questions count
    - Files processed count
    - List of errors encountered
    
    **Use this endpoint if you need:**
    - Error reporting
    - Processing statistics
    - Debugging information
    
    **Example Response:**
    ```json
    {
        "questions": [
            {
                "question": "What is your favorite color?",
                "options": {"1": "Red", "2": "Blue", "3": "Green", "4": "Yellow"},
                "correct_answers": [2, 4]
            }
        ],
        "total_questions": 1,
        "files_processed": 1,
        "errors": []
    }
    ```
    """
    try:
        logger.info(f"Detailed multi-choice extraction request for {len(request.filePaths)} files")
        
        # Validate file paths
        if not request.filePaths:
            raise HTTPException(
                status_code=400,
                detail="No file paths provided"
            )
        
        # Extract questions
        result = multichoice_extractor.extract_from_files(request.filePaths)
        
        # Log results
        logger.info(f"Extracted {result['total_questions']} multi-choice questions from {result['files_processed']} files")
        
        if result['errors']:
            logger.warning(f"Errors encountered: {result['errors']}")
        
        return ExtractMultiChoiceResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Multi-choice extraction error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract multi-choice questions: {str(e)}"
        )

