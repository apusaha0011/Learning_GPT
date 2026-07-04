"""
Configuration module for AI Coach application - DYNAMIC & MULTI-COURSE SUPPORT.
Loads environment variables and provides application settings.
"""

from pydantic_settings import BaseSettings
from typing import List, Dict, Any
from pathlib import Path
import os
import json


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI Configuration
    openai_api_key: str
    llm_model: str = "gpt-4-turbo-preview"
    embedding_model: str = "all-MiniLM-L6-v2"
    temperature: float = 0.7
    max_tokens: int = 1000
    
    # Vector Store Configuration
    vector_store_path: str = "./data/vector_store"
    vector_store_type: str = "faiss"
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k_results: int = 3
    
    # Document Processing
    reference_docs_path: str = "../REFERENCE QUESTIONS AND MATERIALS"
    processed_docs_path: str = "./data/documents"
    courses_config_path: str = "./data/courses_config.json"  # Dynamic course metadata
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost:5174"
    environment: str = "development"
    debug: bool = True
    
    # Rate Limiting
    free_tier_limit: int = 3
    premium_tier_limit: int = 100
    rate_limit_window: int = 3600  # in seconds
    
    # Session Management
    session_expiry: int = 3600  # in seconds
    session_secret_key: str
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "./logs/ai_coach.log"
    
    # Cache Configuration
    enable_cache: bool = True
    cache_ttl: int = 3600
    
    # Environment
    environment: str = "development"
    
    @property
    def base_dir(self) -> Path:
        """Get the base directory of the AI application."""
        return Path(__file__).parent.parent
    
    def get_module_metadata(self, module_number: int, program_id: str = None) -> Dict[str, Any]:
        """
        Get module metadata dynamically from courses config or vector store.
        
        Args:
            module_number: Module number to fetch
            program_id: Optional program/course filter
            
        Returns:
            Module metadata dictionary
        """
        # Try to load from courses config file
        config_path = Path(self.courses_config_path)
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    courses_data = json.load(f)
                
                if program_id and program_id in courses_data:
                    modules = courses_data[program_id].get("modules", {})
                    return modules.get(str(module_number), {})
                
                # Fallback to first program if no program_id specified
                for program_data in courses_data.values():
                    modules = program_data.get("modules", {})
                    if str(module_number) in modules:
                        return modules[str(module_number)]
            except Exception as e:
                print(f"Error loading courses config: {e}")
        
        # Fallback: return generic metadata
        return {
            "module_number": module_number,
            "title": f"Module {module_number}",
            "topics": [],
            "difficulty": "intermediate"
        }
    
    def list_available_modules(self, program_id: str = None) -> List[Dict[str, Any]]:
        """
        List all available modules dynamically.
        
        Args:
            program_id: Optional program/course filter
            
        Returns:
            List of module metadata dictionaries
        """
        config_path = Path(self.courses_config_path)
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    courses_data = json.load(f)
                
                if program_id and program_id in courses_data:
                    modules = courses_data[program_id].get("modules", {})
                    return [v for k, v in sorted(modules.items(), key=lambda x: int(x[0]))]
                
                # Return all modules from all programs
                all_modules = []
                for program_data in courses_data.values():
                    modules = program_data.get("modules", {})
                    all_modules.extend([v for k, v in sorted(modules.items(), key=lambda x: int(x[0]))])
                return all_modules
            except Exception as e:
                print(f"Error loading courses config: {e}")
        
        return []
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        if isinstance(self.cors_origins, list):
            return self.cors_origins
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


# Dynamically discover document files
def get_module_files() -> List[str]:
    """Discover all .docx files in the reference documents path."""
    reference_path = Path(settings.reference_docs_path)
    if reference_path.exists():
        return [f.name for f in reference_path.glob("*.docx") if not f.name.startswith("~")]
    return []


# Get files dynamically
MODULE_FILES = get_module_files()

# Skill levels (configurable)
SKILL_LEVELS = ["beginner", "intermediate", "advanced"]


# Legacy support: Dynamically load metadata from processed files or create default
def load_module_metadata() -> Dict[str, Dict[str, Any]]:
    """Load module metadata dynamically from processed documents."""
    processed_path = Path(settings.processed_docs_path)
    all_chunks_path = processed_path / "all_chunks.json"
    
    metadata = {}
    
    if all_chunks_path.exists():
        try:
            with open(all_chunks_path, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
            
            # Build metadata from chunks
            for chunk in chunks:
                source = chunk.get("source", "")
                if source and source not in metadata:
                    metadata[source] = {
                        "module_number": chunk.get("module_number", 0),
                        "title": chunk.get("title", source.replace(".docx", "")),
                        "topics": chunk.get("topics", []),
                        "difficulty": chunk.get("difficulty", "intermediate")
                    }
        except Exception as e:
            print(f"Error loading module metadata: {e}")
    
    # Fallback: create default metadata for discovered files
    for i, filename in enumerate(MODULE_FILES, 1):
        if filename not in metadata:
            metadata[filename] = {
                "module_number": i,
                "title": filename.replace(".docx", "").replace("_", " "),
                "topics": [],
                "difficulty": "intermediate"
            }
    
    return metadata


MODULE_METADATA = load_module_metadata()
