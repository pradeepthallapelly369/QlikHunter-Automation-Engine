import os
import json
from groq import Groq
from pydantic import BaseModel
from typing import Optional

# Setup Groq client
# This expects GROQ_API_KEY to be present in the environment
client = Groq()

class EvalResult(BaseModel):
    is_match: bool
    reason: str

def evaluate_job(job_dict) -> EvalResult:
    """
    Evaluates whether a job meets the criteria:
    - Qlik Developer
    - Remote (allowing work from India or worldwide) OR Visa Sponsorship
    - Payment in Foreign Currency (not localized INR only)
    """
    if not job_dict.get("description"):
        return EvalResult(is_match=False, reason="No description provided.")
        
    title = job_dict.get("title", "")
    company = job_dict.get("company", "")
    description = job_dict.get("description", "")
    # Truncate to save tokens (first ~3000 chars is usually enough for requirements)
    description = description[:3000] 

    prompt = f"""
    You are an expert HR recruiter evaluating a job description for a highly skilled candidate.
    
    Candidate Profile:
    - 6 years of experience as a Qlik Developer.
    - Located in India.
    
    Candidate Requirements (Job MUST have at least one of these two):
    1. Fully Remote and allows working from India, AND pays in foreign currency (USD, GBP, EUR, etc. - NOT a strictly localized India salary like '10 Lakhs'). 
    2. Offers Visa Sponsorship to relocate to another country.
    
    Job Details:
    Title: {title}
    Company: {company}
    Description: {description}
    
    Evaluate if this job is a strong match for the candidate based on these strict requirements.
    
    Respond in strict JSON with NO markdown formatting, using this schema:
    {{"is_match": bool, "reason": "1-sentence explanation of why it passed or failed"}}
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant", # Updated model name
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        return EvalResult(is_match=data.get("is_match", False), reason=data.get("reason", "No reason parsed."))
        
    except Exception as e:
        print(f"[Evaluator Error] Groq API failed for job '{title}': {e}")
        return EvalResult(is_match=False, reason=f"API Error: {e}")

def filter_jobs(jobs_list):
    """
    Takes a list of raw jobs and returns only those that passed evaluation,
    with the added 'reason' included.
    """
    passed_jobs = []
    total = len(jobs_list)
    print(f"\n[Evaluator] Starting evaluation of {total} jobs using Groq LLM...")
    
    for idx, job in enumerate(jobs_list):
        print(f"Evaluating {idx+1}/{total} - {job.get('title')} at {job.get('company')}...")
        eval_res = evaluate_job(job)
        if eval_res.is_match:
            job['eval_reason'] = eval_res.reason
            passed_jobs.append(job)
            
    print(f"[Evaluator] Finished! {len(passed_jobs)} jobs matched the criteria.")
    return passed_jobs
