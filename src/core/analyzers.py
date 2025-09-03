import json
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from openai import AzureOpenAI
from .config import (
    AZURE_OPENAI_API_VERSION,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_MODEL,
    AZURE_EMBEDDING_MODEL,
    EXTRACTION_PROMPT_1,
    EXTRACTION_PROMPT_2,
    EXTRACTION_PROMPT_3,
    EXTRACTION_PROMPT_4,
    JD_PROMPT
)
import hashlib
import asyncio

# --- In-memory embedding cache ---
_embedding_cache = {}

def _embedding_cache_key(text):
    """Generate cache key for text"""
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def clear_embedding_cache():
    """Clear embedding cache from memory"""
    global _embedding_cache
    _embedding_cache = {}

class ResumeAnalyzer:
    def __init__(self, skill_threshold=0.75):
        self.skill_threshold = skill_threshold
        self.setup_clients()

    def setup_clients(self):
        """Setup OpenAI client (can be Azure, OpenAI, Google, etc.)"""
        self.openai_client = AzureOpenAI(
            api_key=AZURE_OPENAI_API_KEY,
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_version=AZURE_OPENAI_API_VERSION,
        )

    def get_embedding(self, text):
        """Get embeddings using the configured model."""
        key = _embedding_cache_key(text)
        if key in _embedding_cache:
            return _embedding_cache[key]
        try:
            response = self.openai_client.embeddings.create(
                input=text, model=AZURE_EMBEDDING_MODEL
            )
            emb = np.array(response.data[0].embedding)
            _embedding_cache[key] = emb
            return emb
        except Exception as e:
            print(f"❌ Embedding error: {e}")
            return np.zeros(1536)

    async def async_get_embedding(self, text):
        """
        Async wrapper for get_embedding using a thread pool executor.
        This allows concurrent embedding fetches even though the SDK is synchronous.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.get_embedding, text)

    def calculate_semantic_similarity(self, jd_text, resume_text):
        try:
            # Only calculate JD embedding once per process
            if not hasattr(self, "_jd_embedding"):
                self._jd_embedding = self.get_embedding(jd_text)
            jd_vec = self._jd_embedding
            resume_vec = self.get_embedding(resume_text)
            return 100 * float(cosine_similarity([jd_vec], [resume_vec])[0][0])
        except Exception as e:
            print(f"❌ Similarity error: {e}")
            return 0.0

    def extract_full_json(self, input_text, context="resume"):
        """
        Calls the LLM endpoint with the JD or Resume text and returns structured JSON.
        Uses JD_PROMPT for JD context and EXTRACTION_PROMPT_4 for resumes.
        """
        try:
            if context == "jd":
                system_prompt = EXTRACTION_PROMPT_4.strip()
            else:
                system_prompt = EXTRACTION_PROMPT_4.strip()

            response = self.openai_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": input_text.strip()}
                ],
                max_completion_tokens=15000,
                temperature=1,
                top_p=1.0,
                frequency_penalty=0.0,
                presence_penalty=0.0,
                model=AZURE_OPENAI_MODEL
            )

            raw_reply = response.choices[0].message.content.strip()
            clean_reply = raw_reply.replace("```json", "").replace("```", "").strip()

            return json.loads(clean_reply)

        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            return {"skills": [], "education": [], "certificates": [], "all_skills": []}

    def find_skill_intersection(self, jd_skills, resume_skills):
        """
        Returns a set of matched skills between JD and resume using embedding similarity.
        Uses embedding cache for each skill phrase.
        """
        if not jd_skills or not resume_skills:
            return set()

        jd_phrases = [f"experience in {skill.lower()} skill" for skill in jd_skills]
        res_phrases = [f"experience in {skill.lower()} skill" for skill in resume_skills]

        # Use cache for all embeddings
        jd_vecs = [self.get_embedding(p) for p in jd_phrases]
        res_vecs = [self.get_embedding(p) for p in res_phrases]

        matches = set()

        for i, jd_vec in enumerate(jd_vecs):
            for j, res_vec in enumerate(res_vecs):
                sim = cosine_similarity([jd_vec], [res_vec])[0][0]
                if sim > self.skill_threshold:
                    matches.add(jd_skills[i].lower())
                    break  # Once matched, move to next JD skill

        return matches

    async def async_find_skill_intersection(self, jd_skills, resume_skills):
        """
        Async version: Returns a set of matched skills between JD and resume using embedding similarity.
        Uses embedding cache for each skill phrase.
        """
        if not jd_skills or not resume_skills:
            return set()

        jd_phrases = [f"experience in {skill.lower()} skill" for skill in jd_skills]
        res_phrases = [f"experience in {skill.lower()} skill" for skill in resume_skills]

        # Fetch embeddings concurrently using thread pool
        jd_vecs = await asyncio.gather(*(self.async_get_embedding(p) for p in jd_phrases))
        res_vecs = await asyncio.gather(*(self.async_get_embedding(p) for p in res_phrases))

        matches = set()
        for i, jd_vec in enumerate(jd_vecs):
            for j, res_vec in enumerate(res_vecs):
                sim = cosine_similarity([jd_vec], [res_vec])[0][0]
                if sim > self.skill_threshold:
                    matches.add(jd_skills[i].lower())
                    break  # Once matched, move to next JD skill

        return matches

    def calculate_skill_score(
        self,
        jd_skills,
        resume_skills,
        matched_skills,
        bonus_per_skill=0.5,
        max_bonus=10,
    ):
        # Normalize skill casing
        jd_set = set(skill.lower() for skill in jd_skills)
        resume_set = set(skill.lower() for skill in resume_skills)
        matched_set = set(skill.lower() for skill in matched_skills)

        # Base score: matched jd skills / total jd skills
        base_score = (len(matched_set) / len(jd_set)) * 100 if jd_set else 0

        # Extra skills are those not in JD but present in resume
        extra_skills = resume_set - jd_set
        bonus_score = min(len(extra_skills) * bonus_per_skill, max_bonus)

        final_score = min(base_score + bonus_score, 100)
        return round(final_score, 2)

    def calculate_skill_experience_score(
        self,
        jd_skills_with_exp,
        resume_skills_with_exp,
        experience_cap=2,
        experience_weight=3,
        bonus_exp_threshold=2,
        bonus_per_skill=0.25,
        max_bonus=3,
    ):
        # Extract skill names for intersection
        jd_names = [skill["name"] for skill in jd_skills_with_exp if skill.get("name")]
        resume_names = [
            skill["name"] for skill in resume_skills_with_exp if skill.get("name")
        ]

        # Find matched skills using embedding-based intersection (with cache)
        matched_skills = self.find_skill_intersection(jd_names, resume_names)

        # Normalize and build dictionaries for quick lookup
        jd_exp_map = {
            skill["name"].lower(): skill.get("years_experience", 0) or 0
            for skill in jd_skills_with_exp
            if skill.get("name")
        }
        resume_exp_map = {
            skill["name"].lower(): skill.get("years_experience", 0) or 0
            for skill in resume_skills_with_exp
            if skill.get("name")
        }

        total_score = 0.0

        for skill in matched_skills:
            jd_exp = jd_exp_map.get(skill, 0)
            resume_exp = resume_exp_map.get(skill, 0)

            if jd_exp > 0:
                m_exp = min(resume_exp / jd_exp, experience_cap)
                total_score += m_exp * experience_weight
                print(
                    f"Matched exp: {skill} | JD exp: {jd_exp} | Resume exp: {resume_exp} | Score: {m_exp * experience_weight:.2f}"
                )
            else:
                # No experience mentioned in JD; skip
                continue

        jd_set = set(jd_exp_map.keys())
        resume_set = set(resume_exp_map.keys())
        # Bonus: reward extra skills not in JD but with enough experience
        extra_skills = resume_set - jd_set
        extra_skills_with_exp = [
            skill
            for skill in extra_skills
            if resume_exp_map.get(skill, 0) >= bonus_exp_threshold
        ]
        bonus_score = min(len(extra_skills_with_exp) * bonus_per_skill, max_bonus)

        return round(total_score + bonus_score, 2)

    def cleanup(self):
        """Cleanup method to be called after analysis is complete"""
        clear_embedding_cache()
