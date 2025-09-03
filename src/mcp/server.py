import asyncio
import json
import time
from datetime import datetime
from typing import Any
import logging
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# Import your existing handlers and utilities
from .handlers import ResumeRankingHandler
from ..utils.config_manager import config

# Initialize FastMCP server (following official documentation pattern)
mcp = FastMCP("resume-ranking-server")

# Global handler instance
handler = None

async def get_handler():
    """Initialize handler lazily"""
    global handler
    if handler is None:
        handler = ResumeRankingHandler()
    return handler

@mcp.tool()
async def analyze_resumes_bulk(jd_file_path: str, resume_folder: str, skill_threshold: float = 0.75) -> str:
    """Analyze multiple resumes against a job description file and rank them with parallel processing.
    
    Args:
        jd_file_path: Path to job description text file
        resume_folder: Path to folder containing resume files
        skill_threshold: Skill matching threshold (0-1)
    """
    try:
        handler_instance = await get_handler()
        
        # Create request object (reusing your existing structure)
        from .tools import ResumeAnalysisRequest
        request = ResumeAnalysisRequest(
            jd_file_path=jd_file_path,
            resume_folder=resume_folder,
            skill_threshold=skill_threshold
        )
        
        result = await handler_instance.analyze_resumes_bulk(request)
        
        # Return as JSON string (FastMCP handles the rest)
        return json.dumps(result.dict() if hasattr(result, 'dict') else result, indent=2)
        
    except Exception as e:
        logging.error(f"Error in analyze_resumes_bulk: {str(e)}")
        return f"Error: {str(e)}"

@mcp.tool()
async def analyze_single_resume(jd_file_path: str, resume_path: str, skill_threshold: float = 0.75) -> str:
    """Analyze a single resume against a job description file.
    
    Args:
        jd_file_path: Path to job description text file
        resume_path: Path to resume file
        skill_threshold: Skill matching threshold (0-1)
    """
    try:
        handler_instance = await get_handler()
        
        from .tools import SingleResumeAnalysisRequest
        request = SingleResumeAnalysisRequest(
            jd_file_path=jd_file_path,
            resume_path=resume_path,
            skill_threshold=skill_threshold
        )
        
        result = await handler_instance.analyze_single_resume(request)
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logging.error(f"Error in analyze_single_resume: {str(e)}")
        return f"Error: {str(e)}"

@mcp.tool()
async def calculate_semantic_similarity_bulk(jd_file_path: str, resume_folder: str) -> str:
    """Calculate semantic similarity between job description file and all resumes in folder, ranked by similarity.
    
    Args:
        jd_file_path: Path to job description text file
        resume_folder: Path to folder containing resume files
    """
    try:
        handler_instance = await get_handler()
        
        from .tools import SemanticSimilarityBulkRequest
        request = SemanticSimilarityBulkRequest(
            jd_file_path=jd_file_path,
            resume_folder=resume_folder
        )
        
        result = await handler_instance.calculate_semantic_similarity_bulk(request)
        return json.dumps(result.dict() if hasattr(result, 'dict') else result, indent=2)
        
    except Exception as e:
        logging.error(f"Error in calculate_semantic_similarity_bulk: {str(e)}")
        return f"Error: {str(e)}"

@mcp.tool()
async def website_faq(question: str) -> str:
    """Answer questions about the website by providing the link for reference.
    
    Args:
        question: User's question about the website
    """
    try:
        website_url = "https://qubitware.in/"
        
        response = {
            "question": question,
            "website": website_url,
            "message": "Please visit the website above to find information about your question."
        }
        
        return json.dumps(response, indent=2)
        
    except Exception as e:
        logging.error(f"Error in website_faq: {str(e)}") 
        return f"Error: {str(e)}"

@mcp.tool()
async def health_check() -> str:
    """Check server health and configuration status."""
    try:
        result = {
            "status": "healthy",
            "config_valid": config.validate_config(),
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0"
        }
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logging.error(f"Error in health_check: {str(e)}")
        return f"Error: {str(e)}"

# Following the exact pattern from the documentation
if __name__ == "__main__":
    print("starting....")
    # Initialize and run the server (exactly like the weather example)
    mcp.run(transport='stdio')
