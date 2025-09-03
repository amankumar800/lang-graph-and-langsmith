from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional

class ResumeAnalysisRequest(BaseModel):
    jd_file_path: str = Field(description="Path to job description text file")
    resume_folder: str = Field(description="Path to folder containing resume files")
    skill_threshold: float = Field(default=0.75, description="Skill matching threshold")

    @validator('skill_threshold')
    def validate_threshold(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Skill threshold must be between 0 and 1')
        return v

class SingleResumeAnalysisRequest(BaseModel):
    jd_file_path: str = Field(description="Path to job description text file")
    resume_path: str = Field(description="Path to resume file")
    skill_threshold: float = Field(default=0.75, description="Skill matching threshold")

    @validator('skill_threshold')
    def validate_threshold(cls, v):
        if not 0 <= v <= 1:
            raise ValueError('Skill threshold must be between 0 and 1')
        return v

class SemanticSimilarityBulkRequest(BaseModel):
    jd_file_path: str = Field(description="Path to job description text file")
    resume_folder: str = Field(description="Path to folder containing resume files")

class ResumeAnalysisResponse(BaseModel):
    status: str
    results: List[Dict[str, Any]]
    execution_time: float
    total_resumes: int
    errors: List[Dict[str, Any]]

class SemanticSimilarityBulkResponse(BaseModel):
    status: str
    results: List[Dict[str, Any]]
    execution_time: float
    total_resumes: int
    errors: List[Dict[str, Any]]

class HealthCheckResponse(BaseModel):
    status: str
    config_valid: bool
    timestamp: str
