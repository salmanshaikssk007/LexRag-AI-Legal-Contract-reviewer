# config.py
import os
from dotenv import load_dotenv
from pydantic import BaseModel,Field
from langchain_groq import ChatGroq
from langchain_anthropic import ChatAnthropic

load_dotenv()

ENV = os.getenv("ENV", "development")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# Define model configurations for different environments
MODELS = {
    "development": {
        "extraction": "llama-3.1-8b-instant",
        "reasoning": "llama-3.3-70b-versatile",
    },
    "production": {
        "extraction": "claude-haiku-4-5",
        "reasoning": "claude-sonnet-4-5",
    },
}

# Tasks temperature defaults
# extraction = generative/creative tasks  → higher temperature
# reasoning  = grading/strict tasks       → lower temperature
TASK_DEFAULTS ={
    "extraction": {"temperature": 1.0, "max_tokens": 4000},
    "reasoning": {"temperature": 0.0, "max_tokens": 4000},
}
# params validation using pydantic
class ModelParams(BaseModel):
    temperature: float = Field(default=1.0, ge=0.0, le=2.0, description="Sampling temperature for the model.")
    max_tokens: int = Field(default=4000, ge=1, description="Maximum number of tokens to generate.")

# Model registry
class ModelRegistry:
    """
    Single entry point for getting a LangChain chat model.
 
    - Reads model IDs from MODELS
    - Reads temperature/max_tokens defaults from TASK_DEFAULTS
    - Call-site overrides win over defaults
 
    Usage:
        model = ModelRegistry.get("development", "reasoning")
        model = ModelRegistry.get("production", "extraction", temperature=0.3)
    """
    @staticmethod
    def get_model(env:str = "development" , task:str = "reasoning", **overrides) -> dict:
        if env not in MODELS:
            raise ValueError(f"Invalid environment '{env}'. Valid options are: {list(MODELS.keys())}")
        if task not in TASK_DEFAULTS:
            raise ValueError(f"Invalid task '{task}'. Valid options are: {list(TASK_DEFAULTS.keys())}")
        
        task_defaults = TASK_DEFAULTS.get(task,{})
        merged = {**task_defaults, **overrides}
        params = ModelParams(**merged)

        model_id = MODELS[env][task]

        if env == "development":
            return ChatGroq(
                model=model_id,
                api_key=GROQ_API_KEY,
                temperature=params.temperature,
                max_tokens=params.max_tokens
            )
        elif env == "production":
            return ChatAnthropic(
                model=model_id,
                api_key=ANTHROPIC_API_KEY,
                temperature=params.temperature,
                max_tokens=params.max_tokens
            )
        
        
        return {"model_id": model_id, **params}

