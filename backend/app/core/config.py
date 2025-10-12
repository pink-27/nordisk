from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Application
    app_name: str = "Audit Readiness Chatbot"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Database
    database_url: str = "sqlite:///./audit_chatbot.db"
    
    # Google Cloud AI
    google_cloud_project: str = ""
    google_application_credentials: str = ""
    vertex_ai_location: str = "us-central1"
    gemini_model_name: str = "gemini-1.5-pro"
    
    # Redis and Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # Security
    secret_key: str = "your-super-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # File Upload
    max_file_size_mb: int = 50
    upload_dir: str = "./uploads"
    allowed_extensions: List[str] = ["pdf", "docx", "txt", "csv", "xlsx"]
    
    @property
    def MAX_FILE_SIZE(self) -> int:
        """Maximum file size in bytes"""
        return self.max_file_size_mb * 1024 * 1024
    
    @property
    def UPLOAD_DIR(self) -> str:
        """Upload directory path"""
        return self.upload_dir
    
    @property
    def REDIS_URL(self) -> str:
        """Redis URL for Celery"""
        return self.redis_url
    
    # AI/ML
    embedding_model: str = "all-MiniLM-L6-v2"
    confidence_threshold: float = 0.7
    max_query_response_time: int = 10
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }


def get_settings() -> Settings:
    """Get application settings"""
    return Settings()

settings = get_settings()