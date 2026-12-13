from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/krylya_db"
    ADMIN_PASSWORD: str = ""
    ADMIN_SECURE_COOKIE: bool = True
    UPLOAD_DIR: str = "./uploads"
    
    class Config:
        env_file = ".env"

settings = Settings()
