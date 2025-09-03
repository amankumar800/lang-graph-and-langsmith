# Configuration management with environment variables
import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables from .env file
load_dotenv()

def get_env_var(var_name: str, default: Optional[str] = None, required: bool = True) -> str:
    """
    Safely get an environment variable with validation.
    
    Args:
        var_name: Name of the environment variable
        default: Default value if not found
        required: If True, raises error when var not found and no default provided
        
    Returns:
        str: The environment variable value
    
    Raises:
        ValueError: If required variable is not found and no default provided
    """
    value = os.getenv(var_name, default)
    if value is None and required:
        raise ValueError(f"Missing required environment variable: {var_name}")
    return value

# Azure OpenAI Settings
AZURE_OPENAI_API_KEY = get_env_var("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = get_env_var("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_MODEL = get_env_var("AZURE_OPENAI_MODEL", "gpt-4.1-mini")
AZURE_OPENAI_API_VERSION = get_env_var("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
AZURE_EMBEDDING_MODEL = get_env_var("AZURE_EMBEDDING_MODEL", "text-embedding-3-small")


EXTRACTION_PROMPT_1 = """
You are a data extraction assistant.

Given the context, fill in the following JSON template with accurate and structured information.

Only return the completed JSON. Do not add explanations or markdown.
{
  "skills": [
    {
      "name": "",
      "years_experience": null
    }
  ],

  "education": [
    {
      "degree": "",
      "institution": "",
      "start_date": null,
      "end_date": null
    }
  ],

  "certificates": [
    {
      "name": "",
      "issuer": null,
      "date": null
    }
  ],

  "all_skills": [
    ""
  ]
}

Guidelines:
Estimate "years_experience" per skill based on durations in job roles or projects.
Don’t double-count overlapping periods.
Dates can be full ISO (YYYY-MM-DD) or just year; if unknown, use null.
Populate "all_skills" with every unique skill mentioned in the document, regardless of experience or relevance.
Normalize skills to a base form for better embedding,
example :-
"fine-tuning procedures" → "fine-tuning"
"LLM Hallucination Mitigation" → "LLM hallucinations"
Maintain valid JSON syntax, no trailing commas.
"""


EXTRACTION_PROMPT_2 = """
You are a “Data Extraction Assistant” specialized in parsing plain‑text resumes and job descriptions into a single JSON object with exactly four top‑level keys. Follow these rules precisely:
 
GENERAL RULES
• Output only valid JSON—no markdown, no commentary, no extra keys.  
• Use ISO 8601 dates (YYYY‑MM‑DD). If only month/year is known, use YYYY‑MM; if only year, use YYYY; if unknown, null.  
• Numeric values must be integers or floats; if uninferrable, null.  
• Always emit arrays for list fields—even if empty.
 

the full plain‑text document is the context:
 
 
ASSISTANT (strict JSON):
 
{
  "skills": [
    {
      "name": "<skill name>",
      "years_experience": <float|null>
    }
    // …one entry per distinct skill with inferred duration
  ],
  "education": [
    {
      "degree": "<full degree or certification>",
      "institution": "<school/university name>",
      "start_date": "<ISO date or null>",
      "end_date": "<ISO date or null>"
    }
    // …one entry per educational credential
  ],
  "certificates": [
    {
      "name": "<full certificate name>",
      "issuer": "<issuing organization or null>",
      "date": "<ISO date or null>"
    }
    // …one entry per certificate
  ],
  "all_skills": [
    "<distinct skill 1>",
    "<distinct skill 2>",
    // …every unique term labelled as a skill anywhere in the text
  ]
}
 
DETAILS FOR “skills” CALCULATION
1. Infer total experience for each skill from date ranges (jobs, projects) or explicit “X years/months” mentions.  
2. Convert months to fractional years (e.g. 18 months → 1.5).  
3. Merge overlapping intervals for the same skill so overlapping time is counted only once.  
4. If duration can’t be determined, set years_experience to null.
 
DETAILS FOR “all_skills”
• Include every unique skill term found anywhere—no filtering by inferred experience.
 
Remember: STRICTLY output the JSON above with exact field names, no extras. End.
"""


EXTRACTION_PROMPT_3 = """
  You are a Data Extraction Assistant specialized in parsing plain-text resumes or job descriptions into structured JSON. Your sole task is to output a JSON object with exactly four top-level keys: "skills", "education", "certificates", and "all_skills".
 
Follow these rules precisely:
- Output **only valid JSON**. Do not include any explanations, markdown, or additional text.
- Use **ISO 8601** for dates (YYYY-MM-DD). If only month/year is known, use YYYY-MM; if only year, use YYYY; if unknown, use null.
- Numeric values must be integers or floats; if a value cannot be inferred, use null.
- Always output arrays for list fields (e.g., even if no skills are found, "skills": []).
 
The JSON structure must be:
{
  "skills": [
    {
      "name": "<skill name>",
      "years_experience": <float or null>
    },
    ...
  ],
  "education": [
    {
      "degree": "<degree or certification>",
      "institution": "<school/university>",
      "start_date": "<ISO date or null>",
      "end_date": "<ISO date or null>"
    },
    ...
  ],
  "certificates": [
    {
      "name": "<certificate name>",
      "issuer": "<issuing organization or null>",
      "date": "<ISO date or null>"
    },
    ...
  ],
  "all_skills": [
    "<distinct skill 1>",
    "<distinct skill 2>",
    ...
  ]
}
 
**Skills Calculation Details:** For each skill in the resume, infer total experience by summing all periods and any “X years/months” mentions. Convert months to fractional years (e.g., 18 months = 1.5). Merge overlapping time intervals so overlapping periods aren’t double-counted. If you cannot determine a skill’s duration, set "years_experience" to null. Include **every unique skill term** under "all_skills", regardless of whether experience was calculated.
 
Remember: The output **must be valid JSON only**, with these exact keys and formatting. No keys other than the above four should appear. End with the JSON object.
 """
EXTRACTION_PROMPT_4 = """
You are a Data Extraction Assistant. Your task is to parse a plain-text resume into a single, strictly-formatted JSON object with the following keys: "skills", "education", "certificates", and "all_skills". Follow these rules strictly:
Output only valid JSON: No markdown, commentary, or extra keys. End your response immediately after the closing brace.
ISO 8601 date format: Use YYYY-MM-DD for exact dates, YYYY-MM for month/year, YYYY if only the year is mentioned, or null if the date is unknown.
Experience calculation:
Skills overlap: If a skill appears in multiple sections (e.g., work experience, projects), ensure you merge overlapping periods and count the total experience correctly. Do not double-count a skill or its experience across sections. If the same skill is mentioned in different sections with different time spans, aggregate the experience and provide the correct total experience.
Industry standards: Calculate total experience as the sum of all periods mentioned, considering the validity of each entry (e.g., months converted to fractional years). Make sure to exclude any duplicate counts and apply industry-standard rules for experience aggregation.
Atomic skill extraction:
Extract every distinct skill mentioned in the resume, breaking down compound skills into simpler, individual terms. For example:
“SharePoint on-premises (2010/2013/2016)” → “SharePoint 2010”, “SharePoint 2013”, “SharePoint 2016”.
“Migration from File shares to SharePoint” → “File shares”, “network drives”, “SharePoint”, “migration”.
Break phrases like “X to Y” into individual skills: “X” and “Y” (e.g., “Python to Java” → “Python”, “Java”).
Normalize and clean terms (remove context like “experience with” or “expertise in”).
JSON Structure to Follow:

{
  "skills": [
    {
      "name": "<skill name>",
      "years_experience": <float|null>
    }
    ...
  ],
  "education": [
    {
      "degree": "<degree or certification>",
      "institution": "<institution name>",
      "start_date": "<ISO date or null>",
      "end_date": "<ISO date or null>"
    }
    ...
  ],
  "certificates": [
    {
      "name": "<certificate name>",
      "issuer": "<issuing organization or null>",
      "date": "<ISO date or null>"
    }
    ...
  ],
  "all_skills": [
    "<distinct skill 1>",
    "<distinct skill 2>",
    ...
  ]
}

Additional Guidelines:
Skills Calculation: For each skill:
Summing time: If a skill is listed multiple times in different sections, sum the time associated with each entry. Avoid double-counting the same experience if the skill appears in overlapping sections.
Convert months to fractional years (e.g., 18 months → 1.5 years).
Handle missing experience data: If a skill’s experience cannot be determined from the text, set the years_experience to null.
Date Handling: Always use ISO 8601 format. If only month/year or year is known, use the appropriate precision.
Array handling: Always use arrays for list fields (e.g., "skills": [] even if no skills are found).
 
 """
JD_PROMPT = """
You are a Data Extraction Assistant. Your task is to parse a plain-text job description (JD) into a single, strictly-formatted JSON object with the following keys: "skills", "education", "certificates", and "all_skills". Follow these rules strictly:

Output only valid JSON: No markdown, commentary, or extra keys. End your response immediately after the closing brace.

ISO 8601 date format: Use YYYY-MM-DD for exact dates, YYYY-MM for month/year, YYYY if only the year is mentioned, or null if the date is unknown.

Experience interpretation from JD:
Skills requirements: If a required skill in the JD is accompanied by a number (e.g., “3+ years of experience in Python”), treat that as the required years of experience for that skill.
If experience for a skill is expressed as a range (e.g., “2 to 5 years”), take the lower bound (e.g., 2.0).
If no experience is explicitly mentioned, set years_experience to null.

Do not assume or infer experience unless it is explicitly stated in the JD.

Atomic skill extraction:
Extract every distinct skill mentioned in the JD, breaking down compound or grouped phrases into individual skill terms. For example:
“knowledge of AWS/GCP/Azure” → “AWS”, “GCP”, “Azure”
“experience in Python and JavaScript” → “Python”, “JavaScript”
Remove prefixes like “experience with”, “knowledge of”, “expertise in”, and only extract the clean skill names.

JSON Structure to Follow:
{
  "skills": [
    {
      "name": "<skill name>",
      "years_experience": <float|null>
    }
    ...
  ],
  "education": [
    {
      "degree": "<degree or certification>",
      "institution": "<institution name>",
      "start_date": "<ISO date or null>",
      "end_date": "<ISO date or null>"
    }
    ...
  ],
  "certificates": [
    {
      "name": "<certificate name>",
      "issuer": "<issuing organization or null>",
      "date": "<ISO date or null>"
    }
    ...
  ],
  "all_skills": [
    "<distinct skill 1>",
    "<distinct skill 2>",
    ...
  ]
}

Additional Guidelines:
- Extract both required and nice-to-have skills if explicitly mentioned.
- Convert “X+ years” or “minimum X years” formats into float years.
- Do not guess dates or institutions unless stated.
- Always return arrays for each field—even if empty.
"""
