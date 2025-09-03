import asyncio
import time
import os
import csv
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import aiofiles

from ..core.analyzers import ResumeAnalyzer
from ..core.parsers import (
    convert_document_to_text,
)  # Updated import
from ..core.basic_info import extract_basic_info
from ..core.inflation import inflate_scores
from ..utils.config_manager import config
from .error_handler import (
    handle_mcp_errors,
    APIError,
    ProcessingError,
    ValidationError,
    retry_api_call,
)
from .tools import (
    ResumeAnalysisRequest,
    ResumeAnalysisResponse,
    SingleResumeAnalysisRequest,
    SemanticSimilarityBulkRequest,
    SemanticSimilarityBulkResponse,
)


class ResumeRankingHandler:
    def __init__(self):
        if not config.validate_config():
            raise ValidationError(
                "Invalid configuration: Missing required API keys or endpoints"
            )

        self.analyzer = ResumeAnalyzer()
        self.semaphore = asyncio.Semaphore(config.mcp_config.max_concurrent_requests)
        self.executor = ThreadPoolExecutor(
            max_workers=config.processing_config.max_workers
        )

        # Use relative path instead of hardcoded path
        self.outputs_folder = Path(r"C:\Users\adil\Desktop\mcp-stdio\data\outputs")
        self.outputs_folder.mkdir(parents=True, exist_ok=True)

    def _load_jd_text(self, jd_file_path: str) -> str:
        """Load job description text from file"""
        jd_path = Path(jd_file_path)
        if not jd_path.exists():
            raise ValidationError(
                f"Job description file does not exist: {jd_file_path}"
            )

        try:
            with open(jd_path, "r", encoding="utf-8") as f:
                jd_text = f.read().strip()
            if not jd_text:
                raise ValidationError("Job description file is empty")
            return jd_text
        except Exception as e:
            raise ValidationError(f"Failed to read job description file: {str(e)}")

    def _save_csv(
        self,
        results: List[Dict],
        jd_file_path: str,
        csv_type: str,
        fieldnames: List[str],
    ):
        """Generic CSV save function to reduce code duplication"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        jd_filename = Path(jd_file_path).stem

        if csv_type == "single":
            resume_filename = Path(results[0]["filename"]).stem
            csv_filename = (
                f"single_analysis_{jd_filename}_{resume_filename}_{timestamp}.csv"
            )
        else:
            csv_filename = f"{csv_type}_{jd_filename}_{timestamp}.csv"

        csv_path = self.outputs_folder / csv_filename

        if not results:
            return

        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                for result in results:
                    if result.get("status") == "success":
                        csv_row = {k: v for k, v in result.items() if k in fieldnames}
                        writer.writerow(csv_row)

            print(f"CSV file saved: {csv_path}")

        except Exception as e:
            print(f"Error saving CSV file: {str(e)}")
            raise ProcessingError(f"Failed to save CSV file: {str(e)}")

    def _save_bulk_analysis_csv(self, results: List[Dict], jd_file_path: str):
        """Save bulk analysis results to CSV with both composite and inflated scores"""
        fieldnames = [
            "filename",
            "composite_score",
            "inflated_score",
            "semantic_score",
            "skill_score",
            "skill_experience_score",
            "matched_skills_count",
            "matched_skills",
            "total_skills_extracted",
            "email",
            "phone",
            "github",
            "linkedin",
            "extraction_method",
        ]
        self._save_csv(results, jd_file_path, "bulk_analysis", fieldnames)

    def _save_single_analysis_csv(self, result: Dict, jd_file_path: str):
        """Save single analysis results to CSV without scores"""
        fieldnames = [
            "filename",
            "semantic_score",
            "skill_score",
            "skill_experience_score",
            "matched_skills_count",
            "matched_skills",
            "total_skills_extracted",
            "email",
            "phone",
            "github",
            "linkedin",
            "extraction_method",
        ]
        self._save_csv([result], jd_file_path, "single", fieldnames)

    def _save_semantic_similarity_csv(self, results: List[Dict], jd_file_path: str):
        """Save semantic similarity results to CSV"""
        fieldnames = ["filename", "semantic_score"]
        self._save_csv(results, jd_file_path, "semantic_similarity", fieldnames)

    @handle_mcp_errors
    async def analyze_resumes_bulk(
        self, request: ResumeAnalysisRequest
    ) -> ResumeAnalysisResponse:
        """Analyze multiple resumes with parallel processing"""
        start_time = time.time()

        # Load JD text from file
        jd_text = self._load_jd_text(request.jd_file_path)

        resume_folder = Path(request.resume_folder)
        if not resume_folder.exists():
            raise ValidationError(
                f"Resume folder does not exist: {request.resume_folder}"
            )

        # Extract JD information
        jd_json = self.analyzer.extract_full_json(jd_text, "jd")
        jd_skills = jd_json.get("all_skills", [])
        jd_skills_section = jd_json.get("skills", [])

        # Get resume files
        resumes = [
            f
            for f in resume_folder.iterdir()
            if f.suffix.lower() in [".pdf", ".doc", ".docx"]
        ]

        if not resumes:
            raise ProcessingError("No valid resume files found in the specified folder")

        # Process resumes
        if config.processing_config.enable_parallel_processing:
            results = await self._process_resumes_parallel(
                resumes, jd_text, jd_skills, jd_skills_section
            )
        else:
            results = await self._process_resumes_sequential(
                resumes, jd_text, jd_skills, jd_skills_section
            )

        # Filter successful results
        successful_results = [r for r in results if r.get("status") != "error"]

        # Apply inflation and sort
        if successful_results:
            # Apply inflation - this adds 'inflated_score' to each result
            successful_results = inflate_scores(
                successful_results, score_key="composite_score"
            )
            # Sort by inflated score
            successful_results.sort(key=lambda x: x["inflated_score"], reverse=True)

            # Save to CSV
            self._save_bulk_analysis_csv(successful_results, request.jd_file_path)

        execution_time = time.time() - start_time

        return ResumeAnalysisResponse(
            status="success",
            results=successful_results,
            execution_time=execution_time,
            total_resumes=len(successful_results),
            errors=[r for r in results if r.get("status") == "error"],
        )

    @handle_mcp_errors
    async def analyze_single_resume(
        self, request: SingleResumeAnalysisRequest
    ) -> Dict[str, Any]:
        """Analyze a single resume against a job description"""
        # Load JD text from file
        jd_text = self._load_jd_text(request.jd_file_path)

        resume_path = Path(request.resume_path)
        if not resume_path.exists():
            raise ValidationError(f"Resume file does not exist: {request.resume_path}")

        # Extract JD information
        jd_json = self.analyzer.extract_full_json(jd_text, "jd")
        jd_skills = jd_json.get("all_skills", [])
        jd_skills_section = jd_json.get("skills", [])

        result = await self._process_single_resume(
            resume_path, jd_text, jd_skills, jd_skills_section
        )

        # Save to CSV
        self._save_single_analysis_csv(result, request.jd_file_path)

        return {"status": "success", "result": result}

    @handle_mcp_errors
    async def calculate_semantic_similarity_bulk(
        self, request: SemanticSimilarityBulkRequest
    ) -> SemanticSimilarityBulkResponse:
        """Calculate semantic similarity for all resumes in bulk"""
        start_time = time.time()

        # Load JD text from file
        jd_text = self._load_jd_text(request.jd_file_path)

        resume_folder = Path(request.resume_folder)
        if not resume_folder.exists():
            raise ValidationError(
                f"Resume folder does not exist: {request.resume_folder}"
            )

        # Get resume files
        resumes = [
            f
            for f in resume_folder.iterdir()
            if f.suffix.lower() in [".pdf", ".doc", ".docx"]
        ]

        if not resumes:
            raise ProcessingError("No valid resume files found in the specified folder")

        # Process resumes for semantic similarity only
        results = await self._process_resumes_semantic_only(resumes, jd_text)

        # Filter successful results and sort by semantic score
        successful_results = [r for r in results if r.get("status") != "error"]
        if successful_results:
            successful_results.sort(key=lambda x: x["semantic_score"], reverse=True)

            # Save to CSV
            self._save_semantic_similarity_csv(successful_results, request.jd_file_path)

        execution_time = time.time() - start_time

        return SemanticSimilarityBulkResponse(
            status="success",
            results=successful_results,
            execution_time=execution_time,
            total_resumes=len(successful_results),
            errors=[r for r in results if r.get("status") == "error"],
        )

    async def _process_resumes_semantic_only(
        self, resumes: List[Path], jd_text: str
    ) -> List[Dict]:
        """Process resumes for semantic similarity only"""
        tasks = [
            self._process_single_resume_semantic_only(resume_path, jd_text)
            for resume_path in resumes
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error dictionaries
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(
                    {
                        "status": "error",
                        "filename": resumes[i].name,
                        "error": str(result),
                    }
                )
            else:
                processed_results.append(result)

        return processed_results

    async def _process_single_resume_semantic_only(
        self, resume_path: Path, jd_text: str
    ) -> Dict[str, Any]:
        """Process single resume for semantic similarity only using new conversion method"""
        async with self.semaphore:
            try:
                # Use new document conversion method
                (
                    resume_text,
                    extraction_method,
                ) = await asyncio.get_event_loop().run_in_executor(
                    self.executor, convert_document_to_text, str(resume_path)
                )

                if not resume_text:
                    raise ProcessingError(
                        f"Failed to extract text from {resume_path.name}"
                    )

                # Calculate only semantic similarity
                sem_score = self.analyzer.calculate_semantic_similarity(
                    jd_text, resume_text
                )

                return {
                    "filename": resume_path.name,
                    "semantic_score": sem_score,
                    "status": "success",
                }

            except Exception as e:
                raise ProcessingError(f"Failed to process {resume_path.name}: {str(e)}")

    async def _process_resumes_parallel(
        self,
        resumes: List[Path],
        jd_text: str,
        jd_skills: List[str],
        jd_skills_section: List[Dict],
    ) -> List[Dict]:
        """Process resumes in parallel"""
        tasks = [
            self._process_single_resume_safe(
                resume_path, jd_text, jd_skills, jd_skills_section
            )
            for resume_path in resumes
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error dictionaries
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(
                    {
                        "status": "error",
                        "filename": resumes[i].name,
                        "error": str(result),
                    }
                )
            else:
                processed_results.append(result)

        return processed_results

    async def _process_resumes_sequential(
        self,
        resumes: List[Path],
        jd_text: str,
        jd_skills: List[str],
        jd_skills_section: List[Dict],
    ) -> List[Dict]:
        """Process resumes sequentially"""
        results = []
        for resume_path in resumes:
            try:
                result = await self._process_single_resume_safe(
                    resume_path, jd_text, jd_skills, jd_skills_section
                )
                results.append(result)
            except Exception as e:
                results.append(
                    {"status": "error", "filename": resume_path.name, "error": str(e)}
                )
        return results

    async def _process_single_resume_safe(
        self,
        resume_path: Path,
        jd_text: str,
        jd_skills: List[str],
        jd_skills_section: List[Dict],
    ) -> Dict[str, Any]:
        """Thread-safe wrapper for single resume processing"""
        async with self.semaphore:
            return await self._process_single_resume(
                resume_path, jd_text, jd_skills, jd_skills_section
            )

    async def _process_single_resume(
        self,
        resume_path: Path,
        jd_text: str,
        jd_skills: List[str],
        jd_skills_section: List[Dict],
    ) -> Dict[str, Any]:
        """Process a single resume file using new conversion methodology"""
        try:
            # Use new universal document conversion method
            (
                resume_text,
                extraction_method,
            ) = await asyncio.get_event_loop().run_in_executor(
                self.executor, convert_document_to_text, str(resume_path)
            )

            if not resume_text:
                raise ProcessingError(f"Failed to extract text from {resume_path.name}")

            # Calculate scores using extracted text
            sem_score = self.analyzer.calculate_semantic_similarity(
                jd_text, resume_text
            )
            res_json = self.analyzer.extract_full_json(resume_text, "resume")
            res_skills = res_json.get("all_skills", [])
            matched = await self.analyzer.async_find_skill_intersection(
                jd_skills, res_skills
            )
            skill_score = self.analyzer.calculate_skill_score(
                jd_skills, res_skills, matched
            )
            res_skills_section = res_json.get("skills", [])
            skill_exp_score = self.analyzer.calculate_skill_experience_score(
                jd_skills_section, res_skills_section
            )

            # Use configurable weights to calculate composite score
            cfg = config.processing_config
            composite_score = (
                cfg.semantic_weight * sem_score
                + cfg.skill_weight * skill_score
                + cfg.experience_weight * skill_exp_score
            )

            # Extract basic info
            basic_info = await asyncio.get_event_loop().run_in_executor(
                self.executor, extract_basic_info, str(resume_path)
            )

            return {
                "filename": resume_path.name,
                "composite_score": composite_score,
                "semantic_score": sem_score,
                "skill_score": skill_score,
                "skill_experience_score": skill_exp_score,
                "matched_skills_count": len(matched),
                "matched_skills": list(matched),
                "total_skills_extracted": len(res_skills),
                "email": (
                    basic_info.get("emails", [None])[0]
                    if basic_info.get("emails")
                    else None
                ),
                "phone": (
                    basic_info.get("phones", [None])[0]
                    if basic_info.get("phones")
                    else None
                ),
                "github": "; ".join(basic_info.get("github", [])) or None,
                "linkedin": "; ".join(basic_info.get("linkedin", [])) or None,
                "extraction_method": extraction_method,
                "resume_json": res_json,
                "status": "success",
            }

        except Exception as e:
            raise ProcessingError(f"Failed to process {resume_path.name}: {str(e)}")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.executor.shutdown(wait=True)
