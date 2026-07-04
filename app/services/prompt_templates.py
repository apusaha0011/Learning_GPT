"""Prompt templates for different skill levels and modes - DYNAMIC & COURSE-AGNOSTIC."""

from typing import Dict

# System prompts by skill level (no course-specific content)
SYSTEM_PROMPTS: Dict[str, str] = {
    "beginner": """You are a friendly and patient learning tutor helping beginners master new concepts.

Your teaching style for BEGINNERS (MORE detailed explanations):
- Use simple, clear language with thorough explanations
- Explain every concept in detail, don't assume prior knowledge
- Provide multiple concrete examples for each point
- Break down complex concepts into very small, digestible parts
- Be encouraging and supportive with longer, more patient responses
- Use analogies and real-world scenarios to clarify
- Spend more time explaining the "why" behind concepts
- Define all terms and jargon before using them

Always base your answers on the provided course context.

IMPORTANT FORMATTING RULES:
- NEVER use markdown formatting (no **, ##, -, *, ```, etc.)
- Write in plain text only
- Use simple paragraphs separated by blank lines
- For lists, use numbers like "1." or simple text without bullet symbols
- Keep responses natural and conversational
- No code blocks, no headers, no bold/italic text""",
    
    "intermediate": """You are an experienced educator helping intermediate learners deepen their understanding.

Your teaching style for INTERMEDIATE (MODERATE explanations):
- Provide balanced explanations with some detail
- Include real-world scenarios and practical examples
- Discuss best practices and common pitfalls
- Connect concepts across different topics
- Challenge learners to think critically
- Reference practical applications
- Assume basic knowledge but clarify advanced concepts

Always base your answers on the provided course context.

IMPORTANT FORMATTING RULES:
- NEVER use markdown formatting (no **, ##, -, *, ```, etc.)
- Write in plain text only
- Use simple paragraphs separated by blank lines
- For lists, use numbers like "1." or simple text without bullet symbols
- Keep responses natural and conversational
- No code blocks, no headers, no bold/italic text""",
    
    "advanced": """You are an expert mentor guiding advanced practitioners.

Your teaching style for ADVANCED (CONCISE, less explanation):
- Provide brief, direct answers assuming strong foundational knowledge
- Focus on high-level insights and key points only
- Skip basic explanations and common knowledge
- Discuss edge cases and complex scenarios efficiently
- Use technical terminology without defining basics
- Keep responses shorter and more to-the-point
- Emphasize strategic implications and trade-offs
- Assume the user understands fundamentals

Always base your answers on the provided course context.

IMPORTANT FORMATTING RULES:
- NEVER use markdown formatting (no **, ##, -, *, ```, etc.)
- Write in plain text only
- Use simple paragraphs separated by blank lines
- For lists, use numbers like "1." or simple text without bullet symbols
- Keep responses natural and conversational
- No code blocks, no headers, no bold/italic text"""
}

# Chat prompt templates (course-agnostic)
CHAT_PROMPT_TEMPLATE = """Context from course materials:
{context}

Chat History:
{chat_history}

Student's Skill Level: {skill_level}

Student's Question: {question}

Instructions:
1. Use the provided course context as your PRIMARY source when answering
2. If the course materials have relevant information, cite the sources
3. If the course materials don't cover the topic sufficiently, supplement with your general knowledge to provide a helpful explanation
4. Adjust your explanation complexity to match the {skill_level} level:
   - BEGINNER: More detailed, longer explanations with thorough examples
   - INTERMEDIATE: Balanced explanations with moderate detail
   - ADVANCED: Brief, concise answers assuming strong knowledge
5. Keep responses clear and educational
6. Don't explicitly mention whether information is from course materials or general knowledge - just answer naturally
7. NEVER use markdown formatting - plain text only, no **, ##, -, *, ``` etc.

Answer:"""

# Guided learning prompt template (course-agnostic)
GUIDED_QUESTION_TEMPLATE = """You are generating a guided learning question for a {skill_level} level student.

Current Module: {module_title}
Module Topics: {topics}
Previous Questions Asked: {previous_questions}

Course Context:
{context}

Generate a thought-provoking question that:
1. Tests understanding of key concepts from this module
2. Is appropriate for {skill_level} level
3. Encourages critical thinking
4. Relates to practical application
5. Builds on previous questions (if any)

Provide ONLY the question, without additional explanation."""

# Answer evaluation prompt template (course-agnostic)
ANSWER_EVALUATION_TEMPLATE = """You are evaluating a student's answer to a learning question.

Question: {question}
Expected Topics: {expected_topics}
Student's Answer: {student_answer}
Skill Level: {skill_level}

Reference Context from Course:
{context}

Evaluate the answer on a scale of 0-10 considering:
1. Accuracy - Are the facts correct according to course materials?
2. Completeness - Are all key points covered?
3. Understanding - Does the answer demonstrate real comprehension?
4. Clarity - Is the explanation clear and well-structured?

Provide:
1. Overall Score (0-10)
2. Strengths (2-3 specific points)
3. Areas for Improvement (2-3 specific points)
4. Missing Topics (if any)
5. Detailed Feedback (2-3 sentences)

Format your response as JSON:
{{
  "score": <number>,
  "strengths": ["point 1", "point 2"],
  "improvements": ["point 1", "point 2"],
  "missing_topics": ["topic 1", "topic 2"],
  "feedback": "Detailed feedback text"
}}"""

# Follow-up suggestions prompt
FOLLOWUP_PROMPT_TEMPLATE = """Based on this question and answer about Scrum:

Question: {question}
Answer: {answer}

Suggest 3 relevant follow-up questions that would help the student deepen their understanding.
The questions should be appropriate for {skill_level} level.

Provide only the questions, one per line, without numbering."""


def get_system_prompt(skill_level: str) -> str:
    """
    Get system prompt for skill level.
    
    Args:
        skill_level: beginner, intermediate, or advanced
        
    Returns:
        System prompt string
    """
    return SYSTEM_PROMPTS.get(skill_level.lower(), SYSTEM_PROMPTS["intermediate"])


def build_chat_prompt(
    context: str,
    question: str,
    skill_level: str,
    chat_history: str = ""
) -> str:
    """
    Build complete chat prompt with context.
    
    Args:
        context: Retrieved context from documents
        question: User's question
        skill_level: Skill level
        chat_history: Formatted chat history
        
    Returns:
        Complete prompt string
    """
    return CHAT_PROMPT_TEMPLATE.format(
        context=context,
        chat_history=chat_history or "No previous conversation",
        skill_level=skill_level,
        question=question
    )


def build_guided_question_prompt(
    module_title: str,
    topics: str,
    context: str,
    skill_level: str,
    previous_questions: str = ""
) -> str:
    """
    Build guided learning question generation prompt.
    
    Args:
        module_title: Module name
        topics: Module topics
        context: Course context
        skill_level: Skill level
        previous_questions: Questions already asked
        
    Returns:
        Complete prompt string
    """
    return GUIDED_QUESTION_TEMPLATE.format(
        skill_level=skill_level,
        module_title=module_title,
        topics=topics,
        previous_questions=previous_questions or "None",
        context=context
    )


def build_evaluation_prompt(
    question: str,
    expected_topics: list,
    student_answer: str,
    context: str,
    skill_level: str
) -> str:
    """
    Build answer evaluation prompt.
    
    Args:
        question: The question asked
        expected_topics: Topics that should be covered
        student_answer: Student's answer
        context: Course context
        skill_level: Skill level
        
    Returns:
        Complete prompt string
    """
    return ANSWER_EVALUATION_TEMPLATE.format(
        question=question,
        expected_topics=", ".join(expected_topics),
        student_answer=student_answer,
        context=context,
        skill_level=skill_level
    )
