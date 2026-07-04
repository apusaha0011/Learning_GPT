"""
RAG (Retrieval-Augmented Generation) Chain
Combines vector search with LLM generation for context-aware responses.
Supports course-specific document retrieval using course_id.
"""

import time
from typing import List, Dict, Any, Optional
from fastapi import HTTPException

from app.config import settings
from app.services.vector_store import vector_store
from app.services.course_vector_store import course_vector_store
from app.services.prompt_templates import (
    get_system_prompt,
    build_chat_prompt,
    build_guided_question_prompt,
    FOLLOWUP_PROMPT_TEMPLATE
)
from app.models.chat import ChatMessage, Source, ChatMetadata
from app.utils.logger import logger
from app.utils.helpers import calculate_tokens_estimate
from app.utils.openai_client import RobustOpenAIClient
from app.utils.json_parser import safe_parse_evaluation_response, safe_parse_question_response


class RAGChain:
    """RAG chain for context-aware question answering."""
    
    def __init__(self):
        """Initialize RAG chain."""
        self.openai_client = RobustOpenAIClient(
            api_key=settings.openai_api_key,
            model=settings.llm_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens
        )
        self.model = settings.llm_model
        self.temperature = settings.temperature
        self.max_tokens = settings.max_tokens
        
        # Ensure vector store is loaded
        try:
            vector_store.load_index()
        except FileNotFoundError:
            logger.warning("Vector store not initialized. Please build index first.")
    
    def _format_chat_history(self, chat_history: List[ChatMessage]) -> str:
        """Format chat history for prompt."""
        if not chat_history:
            return "No previous conversation"
        
        formatted = []
        for msg in chat_history[-5:]:  # Last 5 messages for context
            role = "Student" if msg.sender == "user" else "AI Coach"
            formatted.append(f"{role}: {msg.text}")
        
        return "\n".join(formatted)
    
    def _format_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks as context."""
        if not chunks:
            return "No relevant context found in course materials."
        
        formatted = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("source", "Unknown")
            module_title = chunk.get("title", "Unknown Module")
            text = chunk.get("text", "")
            
            formatted.append(f"[Source {i}: {module_title} - {source}]\n{text}")
        
        return "\n\n".join(formatted)
    
    def _get_fallback_suggestions(self, course_id: str, skill_level: str) -> List[str]:
        """
        Generate dynamic fallback suggestions based on available content.
        
        Args:
            course_id: Course identifier
            skill_level: User's skill level
            
        Returns:
            List of suggested questions
        """
        try:
            # Get a sample of chunks from the course vector store
            sample_chunks = course_vector_store.search(
                query="overview introduction basics",
                course_id=course_id,
                top_k=5
            )
            
            if not sample_chunks:
                return [
                    "What topics are covered in this course?",
                    "Can you give me an overview?",
                    "What should I learn first?"
                ]
            
            # Extract topics dynamically from chunk metadata
            suggestions = []
            seen_topics = set()
            
            for chunk in sample_chunks:
                topics = chunk.get("topics", [])
                title = chunk.get("title", "")
                
                # Create questions from topics
                for topic in topics[:2]:  # Max 2 topics per chunk
                    if topic and topic.lower() not in seen_topics:
                        seen_topics.add(topic.lower())
                        suggestions.append(f"What is {topic}?")
                
                # Add module-based question
                if title and len(suggestions) < 3:
                    suggestions.append(f"Tell me about {title}")
            
            # Return up to 3 unique suggestions
            return suggestions[:3] if suggestions else [
                "What are the main concepts in this course?",
                "Can you explain the key topics?",
                "What should I focus on learning?"
            ]
            
        except Exception as e:
            logger.warning(f"Failed to generate fallback suggestions: {str(e)}")
            return [
                "What topics are covered?",
                "Can you give me an overview?",
                "What should I learn first?"
            ]
    
    def generate_chat_response(
        self,
        message: str,
        skill_level: str,
        chat_history: List[ChatMessage] = None,
        course_id: str = None
    ) -> Dict[str, Any]:
        """
        Generate AI response for chat message using RAG.
        
        Args:
            message: User's question
            skill_level: Skill level (beginner/intermediate/advanced)
            chat_history: Previous conversation
            course_id: Course identifier for document retrieval
            
        Returns:
            Dictionary with response, sources, and metadata
        """
        start_time = time.time()
        
        # Validate input
        if not message or not message.strip():
            logger.warning("Empty message received")
            
            # Get dynamic fallback suggestions from available content
            fallback_suggestions = self._get_fallback_suggestions(course_id, skill_level) if course_id else [
                "What topics are covered?",
                "Can you give me an overview?",
                "What should I learn first?"
            ]
            
            return {
                "response": "I didn't receive a question. Please ask me something about the course!",
                "sources": [],
                "metadata": ChatMetadata(
                    tokens_used=0,
                    response_time_ms=0,
                    model_used=self.model,
                    skill_level=skill_level
                ),
                "follow_up_suggestions": fallback_suggestions
            }
        
        # Sanitize message
        message = message.strip()[:2000]  # Cap at 2000 chars
        
        # Step 1: Retrieve relevant context from course-specific vector store
        logger.info(f"Processing chat query for course '{course_id}': '{message[:50]}...'")
        try:
            if course_id:
                # Use course-specific vector store
                retrieved_chunks = course_vector_store.search(
                    query=message,
                    course_id=course_id,
                    top_k=settings.top_k_results,
                    skill_level=skill_level if skill_level != "advanced" else None
                )
            else:
                # Fallback to old vector store for backward compatibility
                retrieved_chunks = vector_store.search(
                    query=message,
                    top_k=settings.top_k_results,
                    skill_level=skill_level if skill_level != "advanced" else None
                )
        except Exception as e:
            logger.error(f"Vector search error: {str(e)}")
            retrieved_chunks = []
        
        # Filter chunks by relevance threshold
        min_relevance = 0.2  # Only use chunks with >20% relevance (adjusted for FAISS cosine similarity)
        retrieved_chunks = [c for c in retrieved_chunks if c.get("relevance", 0) >= min_relevance]
        
        # Detect if message is a greeting or general question
        greetings = ['hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening', 'how are you', 'whats up', "what's up"]
        message_lower = message.lower().strip()
        is_greeting = any(greeting in message_lower for greeting in greetings) and len(message.split()) < 10
        
        # Step 2: Decide on response strategy
        if not retrieved_chunks and not is_greeting:
            # No documents found but not a greeting - use OpenAI's general knowledge with context awareness
            logger.info(f"No relevant documents found. Using OpenAI general knowledge for: '{message[:50]}'")
            
            # Build prompt for general knowledge with course context awareness
            system_prompt = get_system_prompt(skill_level)
            
            # Enhanced prompt that uses general AI knowledge
            user_prompt = f"""The user is asking about a topic in the context of a course (Course ID: {course_id or 'general'}).
While I don't have specific course materials for this question, I should provide a helpful answer using my general knowledge.

User's skill level: {skill_level}
User's question: {message}

Provide a clear, helpful answer tailored to their skill level. If the topic relates to the course subject, explain it thoroughly. For greetings or casual questions, respond naturally and offer to help with course topics.

If this is a technical/course-related question and you know the answer from your training, provide it. Otherwise, acknowledge the limitation and offer to help with related topics."""
            
            # Generate response using OpenAI general knowledge
            try:
                result = self.openai_client.chat_completion(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ]
                )
                
                response_text = result["content"]
                tokens_used = result["tokens_used"]
                
                # Generate contextual follow-ups
                follow_ups = self._generate_followups(message, response_text, skill_level)
                
                response_time = int((time.time() - start_time) * 1000)
                
                return {
                    "response": response_text,
                    "sources": [],  # No course-specific sources
                    "metadata": ChatMetadata(
                        tokens_used=tokens_used,
                        response_time_ms=response_time,
                        model_used=self.model,
                        skill_level=skill_level
                    ),
                    "follow_up_suggestions": follow_ups or self._get_fallback_suggestions(course_id, skill_level)
                }
                
            except Exception as e:
                logger.error(f"Error using OpenAI general knowledge: {str(e)}")
                # Final fallback
                return {
                    "response": "I'm here to help you learn! Could you please rephrase your question or ask about a specific topic from the course?",
                    "sources": [],
                    "metadata": ChatMetadata(
                        tokens_used=0,
                        response_time_ms=int((time.time() - start_time) * 1000),
                        model_used=self.model,
                        skill_level=skill_level
                    ),
                    "follow_up_suggestions": self._get_fallback_suggestions(course_id, skill_level) if course_id else [
                        "What topics are covered?",
                        "Can you give me an overview?",
                        "What should I learn first?"
                    ]
                }
        
        # Step 2b: Format context and history (when documents found or greeting)
        context = self._format_context(retrieved_chunks) if retrieved_chunks else "No specific course materials available."
        history = self._format_chat_history(chat_history or [])
        
        # Step 3: Build prompt - enhanced to use both course materials AND general knowledge
        system_prompt = get_system_prompt(skill_level)
        
        if retrieved_chunks:
            # Has course materials - use standard RAG approach
            user_prompt = build_chat_prompt(
                context=context,
                question=message,
                skill_level=skill_level,
                chat_history=history
            )
        else:
            # Greeting or general question - use conversational approach
            user_prompt = f"""Chat History:
{history}

The user is asking: {message}

Since specific course materials are not available for this query, respond naturally and helpfully using your general knowledge. Tailor your response to the {skill_level} skill level.

{'Greet them warmly and offer to help with course topics or questions they might have.' if is_greeting else 'Provide a clear, helpful answer based on your training knowledge. If relevant to the course subject, explain thoroughly.'}"""
        
        # Step 4: Generate response with OpenAI (using robust client with retry logic)
        logger.info(f"Generating response with {self.model}")
        
        try:
            result = self.openai_client.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            response_text = result["content"]
            tokens_used = result["tokens_used"]
            
            # Validate response quality
            if not response_text or len(response_text.strip()) < 20:
                logger.warning("Response too short, using fallback")
                response_text = f"I apologize for the brief response. Based on the course materials:\n\n{context[:300]}...\n\nPlease ask your question in a different way for a more detailed answer."
                tokens_used = 0
                
        except HTTPException as e:
            # User-friendly error already formatted by robust client
            logger.error(f"OpenAI API error: {e.detail}")
            
            # Provide fallback response with context
            response_text = f"I'm having trouble connecting to the AI service right now. Here's what I found in the course materials:\n\n{context[:300]}...\n\nPlease try again in a moment."
            tokens_used = 0
            
        except Exception as e:
            logger.error(f"Unexpected error generating response: {str(e)}", exc_info=True)
            response_text = "I apologize, but I encountered an unexpected error. Please try rephrasing your question."
            tokens_used = 0
        
        # Step 5: Generate follow-up suggestions
        follow_ups = self._generate_followups(message, response_text, skill_level)
        
        # Step 6: Format sources
        sources = []
        for chunk in retrieved_chunks:
            sources.append(Source(
                module=chunk.get("source", "Unknown"),
                chunk_id=chunk.get("chunk_id", 0),
                relevance=chunk.get("relevance", 0.0),
                content_preview=chunk.get("text", "")[:150]
            ))
        
        # Step 7: Create metadata
        response_time = int((time.time() - start_time) * 1000)
        metadata = ChatMetadata(
            tokens_used=tokens_used,
            response_time_ms=response_time,
            model_used=self.model,
            skill_level=skill_level
        )
        
        logger.info(f"Response generated in {response_time}ms using {tokens_used} tokens")
        
        return {
            "response": response_text,
            "sources": sources,
            "metadata": metadata,
            "follow_up_suggestions": follow_ups
        }
    
    def _generate_followups(
        self,
        question: str,
        answer: str,
        skill_level: str
    ) -> Optional[List[str]]:
        """Generate follow-up question suggestions."""
        try:
            prompt = FOLLOWUP_PROMPT_TEMPLATE.format(
                question=question,
                answer=answer[:500],  # Truncate for token efficiency
                skill_level=skill_level
            )
            
            # Use cheaper model for suggestions
            result = self.openai_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8,
                max_tokens=150,
                model="gpt-3.5-turbo"
            )
            
            suggestions_text = result["content"]
            suggestions = [s.strip() for s in suggestions_text.split('\n') if s.strip()]
            
            return suggestions[:3]  # Return max 3 suggestions
            
        except Exception as e:
            logger.warning(f"Failed to generate follow-ups: {str(e)}")
            return None
    
    def generate_guided_question(
        self,
        module_number: int,
        skill_level: str,
        previous_questions: List[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a guided learning question for a module.
        
        Args:
            module_number: Module number (1-6)
            skill_level: Skill level
            previous_questions: Questions already asked
            
        Returns:
            Dictionary with question and metadata
        """
        # Get module context
        retrieved_chunks = vector_store.search(
            query=f"module {module_number} topics overview",
            top_k=3,
            module_filter=module_number
        )
        
        if not retrieved_chunks:
            return {
                "question": "Unable to generate question. Module context not found.",
                "expected_topics": [],
                "hints": [],
                "difficulty": skill_level,
                "module_number": module_number
            }
        
        # Get module metadata
        module_title = retrieved_chunks[0].get("title", f"Module {module_number}")
        topics = ", ".join(retrieved_chunks[0].get("topics", []))
        context = self._format_context(retrieved_chunks)
        
        # Build prompt
        prev_q = "\n".join(previous_questions or [])
        prompt = build_guided_question_prompt(
            module_title=module_title,
            topics=topics,
            context=context,
            skill_level=skill_level,
            previous_questions=prev_q
        )
        
        # Generate question
        try:
            result = self.openai_client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=200
            )
            
            question = result["content"].strip()
            
            # Use robust parser to clean up question
            question = safe_parse_question_response(question)
            
        except Exception as e:
            logger.error(f"Error generating guided question: {str(e)}")
            question = f"Can you explain the key concepts in {module_title}?"
        
        return {
            "question": question,
            "expected_topics": retrieved_chunks[0].get("topics", []),
            "hints": [f"Review {module_title} materials"],
            "difficulty": skill_level,
            "module_number": module_number
        }
    
    def evaluate_answer(
        self,
        question: str,
        user_answer: str,
        expected_topics: Optional[List[str]] = None,
        skill_level: str = "beginner",
        module_number: Optional[int] = None,
        course_id: Optional[str] = None
    ) -> dict:
        """
        Evaluate student's answer using AI and course materials.
        
        Args:
            question: The question that was asked
            user_answer: Student's answer
            expected_topics: Topics the answer should cover
            skill_level: beginner/intermediate/advanced
            module_number: Optional module filter
            course_id: Course identifier for context retrieval
            
        Returns:
            dict with is_correct, score, feedback, missing_points, strengths
        """
        import time
        import json
        start_time = time.time()
        
        logger.info(f"Evaluating answer for question: '{question[:50]}...' in course: {course_id}")
        
        # Retrieve relevant context from course-specific vector store
        if course_id:
            retrieved_chunks = course_vector_store.search(
                query=question,
                course_id=course_id,
                top_k=3,
                skill_level=skill_level
            )
        else:
            # Fallback to old vector store
            retrieved_chunks = vector_store.search(
                query=question,
                top_k=3,
                skill_level=skill_level,
                module_filter=module_number
            )
        
        # Build context from retrieved chunks
        context_parts = []
        for i, chunk in enumerate(retrieved_chunks[:3], 1):
            context_parts.append(f"[Source {i}] {chunk['text']}")
        context = "\n\n".join(context_parts) if context_parts else "No specific course reference available."
        
        # Build expected topics string
        topics_str = ", ".join(expected_topics) if expected_topics else "General understanding of the topic"
        
        # Build evaluation prompt
        from app.services.prompt_templates import ANSWER_EVALUATION_TEMPLATE
        evaluation_prompt = ANSWER_EVALUATION_TEMPLATE.format(
            question=question,
            expected_topics=topics_str,
            student_answer=user_answer,
            skill_level=skill_level,
            context=context
        )
        
        # Call OpenAI for evaluation (using robust client)
        try:
            messages = [
                {"role": "system", "content": "You are an expert learning coach evaluating student answers."},
                {"role": "user", "content": evaluation_prompt}
            ]
            
            result = self.openai_client.chat_completion(
                messages=messages,
                temperature=0.3,  # Lower temperature for consistent evaluation
                max_tokens=1000
            )
            
            response_text = result["content"]
            tokens_used = result["tokens_used"]
            
            # Use robust JSON parser
            eval_result = safe_parse_evaluation_response(response_text)
            
            # Convert score from 0-10 to 0-100 and determine correctness
            score_out_of_10 = eval_result["score"]
            score_out_of_100 = score_out_of_10 * 10
            is_correct = score_out_of_100 >= 60  # 60% threshold for "correct"
            
            response_time = int((time.time() - start_time) * 1000)
            
            return {
                "is_correct": is_correct,
                "score": round(score_out_of_100, 1),
                "feedback": eval_result["feedback"],
                "missing_points": eval_result["missing_topics"],
                "strengths": eval_result["strengths"],
                "areas_for_improvement": eval_result["improvements"],
                "next_question_suggested": is_correct,
                "sources": [
                    {
                        "document": chunk.get("source", "Unknown"),
                        "module": chunk.get("module", 0),
                        "relevance_score": chunk.get("score", 0)
                    }
                    for chunk in retrieved_chunks[:3]
                ],
                "metadata": {
                    "tokens_used": tokens_used,
                    "response_time_ms": response_time,
                    "model_used": self.model,
                    "skill_level": skill_level
                }
            }
                
        except Exception as e:
            logger.error(f"Evaluation error: {str(e)}", exc_info=True)
            # Return graceful fallback instead of crashing
            return {
                "is_correct": False,
                "score": 50.0,
                "feedback": "I'm having trouble evaluating your answer right now. Please try again in a moment.",
                "missing_points": [],
                "strengths": ["Answer provided"],
                "areas_for_improvement": ["Please try submitting your answer again"],
                "next_question_suggested": False,
                "sources": [],
                "metadata": {
                    "tokens_used": 0,
                    "response_time_ms": int((time.time() - start_time) * 1000),
                    "model_used": self.model,
                    "skill_level": skill_level,
                    "error": str(e)
                }
            }


# Global RAG chain instance
rag_chain = RAGChain()
