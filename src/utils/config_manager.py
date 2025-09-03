import os
from typing import Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv
import json

load_dotenv()

@dataclass
class AzureOpenAIConfig:
    api_key: str
    endpoint: str
    model: str
    api_version: str
    embedding_model: str
    max_tokens: int = 4000
    temperature: float = 0.1
    max_retries: int = 3
    timeout: int = 30

@dataclass
class MCPConfig:
    server_port: int = 8080
    server_host: str = "localhost"
    max_concurrent_requests: int = 10
    request_timeout: int = 300

@dataclass
class ProcessingConfig:
    skill_threshold: float = 0.75
    semantic_weight: float = 0.1
    skill_weight: float = 0.6
    experience_weight: float = 0.3
    enable_parallel_processing: bool = True
    max_workers: int = 4

class ConfigManager:
    def __init__(self):
        self.azure_config = self._load_azure_config()
        self.mcp_config = self._load_mcp_config()
        self.processing_config = self._load_processing_config()
        self.prompts = self._load_prompts()
    
    def _load_azure_config(self) -> AzureOpenAIConfig:
        return AzureOpenAIConfig(
            api_key=os.getenv('AZURE_OPENAI_API_KEY', ''),
            endpoint=os.getenv('AZURE_OPENAI_ENDPOINT', ''),
            model=os.getenv('AZURE_OPENAI_MODEL', 'gpt-4-turbo-mini'),
            api_version=os.getenv('AZURE_OPENAI_API_VERSION', '2024-12-01-preview'),
            embedding_model=os.getenv('AZURE_EMBEDDING_MODEL', 'text-embedding-3-small'),
            max_tokens=int(os.getenv('AZURE_MAX_TOKENS', '4000')),
            temperature=float(os.getenv('AZURE_TEMPERATURE', '0.1')),
            max_retries=int(os.getenv('AZURE_MAX_RETRIES', '3')),
            timeout=int(os.getenv('AZURE_TIMEOUT', '30'))
        )
    
    def _load_mcp_config(self) -> MCPConfig:
        return MCPConfig(
            server_port=int(os.getenv('MCP_SERVER_PORT', '8080')),
            server_host=os.getenv('MCP_SERVER_HOST', 'localhost'),
            max_concurrent_requests=int(os.getenv('MCP_MAX_CONCURRENT', '10')),
            request_timeout=int(os.getenv('MCP_REQUEST_TIMEOUT', '300'))
        )
    
    def _load_processing_config(self) -> ProcessingConfig:
        return ProcessingConfig(
            skill_threshold=float(os.getenv('SKILL_THRESHOLD', '0.75')),
            semantic_weight=float(os.getenv('SEMANTIC_WEIGHT', '0.1')),
            skill_weight=float(os.getenv('SKILL_WEIGHT', '0.6')),
            experience_weight=float(os.getenv('EXPERIENCE_WEIGHT', '0.3')),
            enable_parallel_processing=os.getenv('ENABLE_PARALLEL', 'true').lower() == 'true',
            max_workers=int(os.getenv('MAX_WORKERS', '4'))
        )
    
    def _load_prompts(self) -> Dict[str, str]:
        return {
            'resume_extraction': """
Extract the following information from the resume text in JSON format:
- personal_info: name, email, phone, location
- skills: technical skills with proficiency levels
- experience: work experience with years and details
- education: degrees, certifications, institutions
- all_skills: flat list of all skills mentioned
- certificates: professional certifications

Format as valid JSON only.
""",
            'jd_extraction': """
Extract the following information from the job description in JSON format:
- required_skills: must-have technical skills
- preferred_skills: nice-to-have skills
- experience_requirements: years and type of experience needed
- education_requirements: degree and certification requirements
- all_skills: flat list of all skills mentioned
- job_title: position title
- company_info: company name and details

Format as valid JSON only.
"""
        }
    
    def get_prompt(self, prompt_type: str) -> str:
        return self.prompts.get(prompt_type, "")
    
    def validate_config(self) -> bool:
        """Validate that all required configuration is present"""
        required_fields = [
            self.azure_config.api_key,
            self.azure_config.endpoint,
            self.azure_config.model
        ]
        return all(field for field in required_fields)

# Global config instance
config = ConfigManager()
