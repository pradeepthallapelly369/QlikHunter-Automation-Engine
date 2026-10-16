from dotenv import load_dotenv
load_dotenv()
import os
import json
import requests
from pydantic import BaseModel
import db

class EvalResult(BaseModel):
    is_match: bool
    reason: str

# ── Groq lazy client ─────────────────────────────────────────────────────────
_groq_client = None
def get_groq_client():
    global _groq_client
    if _groq_client is None:
        from groq import Groq
        _groq_client = Groq()
    return _groq_client

# ── OpenRouter free model discovery ─────────────────────────────────────────
_free_models_cache = None
def get_free_openrouter_models():
    global _free_models_cache
    if _free_models_cache is not None:
        return _free_models_cache
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        return []
    try:
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get("https://openrouter.ai/api/v1/models", headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            free_list = []
            for m in data.get("data", []):
                pricing = m.get("pricing", {})
                if str(pricing.get("prompt")) == "0" and str(pricing.get("completion")) == "0":
                    model_id = m.get("id", "")
                    if any(x in model_id.lower() for x in ["lyria", "clip", "imagen", "flux"]):
                        continue
                    free_list.append(model_id)

            priority_prefixes = ["google", "meta-llama", "qwen", "mistralai", "nvidia"]
            def priority_key(mid):
                prefix = mid.split('/')[0]
                try:
                    return priority_prefixes.index(prefix)
                except ValueError:
                    return len(priority_prefixes)

            free_list.sort(key=priority_key)
            _free_models_cache = free_list
            print(f"[Evaluator] Loaded {len(free_list)} free OpenRouter models.")
            return free_list
    except Exception as e:
        print(f"[Evaluator] Warning: Failed to fetch free models from OpenRouter: {e}")
    return []

# ── Candidate profile (from CV) ──────────────────────────────────────────────
CANDIDATE_PROFILE = """
Candidate: Pradeep Thallapelly
Location: Hyderabad, India
Experience: 6+ years

Core Skills:
- Qlik Sense (Dashboard Design, Data Modeling, Set Analysis, QVD Creation, Security Rules, Performance Optimization, NPrinting, Ad-hoc Reporting, KPI Dashboards)
- QlikView development
- Power BI (migration target platform)
- SQL, MS SQL Server, Oracle, Hadoop, Hive, Snowflake, Star Schema, Fact & Dimension Tables
- Databricks, dbt (modular modeling, schema tests, data quality checks)
- ETL/ELT Pipeline Design, Incremental Loads, Data Transformations, Data Warehousing
- Data Migration & Reconciliation (AI-assisted)

Job Requirements (must meet AT LEAST ONE):
1. Fully Remote (Work From Home / Work From Anywhere) — with pay in USD, GBP, EUR, AUD, CAD (NOT India-local INR salary only)
2. Offers Visa Sponsorship to relocate internationally

Compensation Target: $60K–$120K USD equivalent per year
"""

# ── LLM evaluation via OpenRouter ───────────────────────────────────────────
def evaluate_via_openrouter(prompt: str) -> EvalResult:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not set")

    models = get_free_openrouter_models()
    fallback = [
        "google/gemma-3-27b-it:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "qwen/qwen-2.5-72b-instruct:free",
    ]
    models_to_try = models if models else fallback

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/pradeepthallapelly369/QlikHunter",
        "X-Title": "QlikHunter",
    }

    last_error = None
    for model in models_to_try[:6]:  # Try top 6 free models
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
            "response_format": {"type": "json_object"}
        }
        try:
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers, json=payload, timeout=20
            )
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices and isinstance(choices, list):
                    content = choices[0].get("message", {}).get("content", "")
                    if content:
                        parsed = json.loads(content)
                        return EvalResult(
                            is_match=bool(parsed.get("is_match", False)),
                            reason=str(parsed.get("reason", "No reason parsed."))
                        )
            elif resp.status_code in (429, 503):
                last_error = f"HTTP {resp.status_code} rate limit"
                continue
            else:
                last_error = f"HTTP {resp.status_code}"
        except Exception as e:
            last_error = str(e)

    raise RuntimeError(f"All OpenRouter models failed. Last: {last_error}")

# ── Heuristic Fallback ────────────────────────────────────────────────────────
def evaluate_via_heuristics(job_dict) -> EvalResult:
    """Smart heuristic evaluator when LLM APIs are unreachable/rate-limited."""
    title = str(job_dict.get("title", "")).lower()
    company = str(job_dict.get("company", "")).lower()
    location = str(job_dict.get("location", "")).lower()
    desc = str(job_dict.get("description", "")).lower()
    full_text = f"{title} {company} {location} {desc}"

    # MANDATORY: Job must mention Qlik in title, company, or description
    qlik_match = any(kw in full_text for kw in ["qlik", "qliksense", "qlikview"])

    if not qlik_match:
        reason = f"Heuristic Skip: Role ({title}) does not require Qlik."
        return EvalResult(is_match=False, reason=reason)

    is_remote = any(kw in full_text for kw in ["remote", "work from home", "wfh", "anywhere", "worldwide", "distributed"])
    is_visa = any(kw in full_text for kw in ["visa sponsorship", "relocation", "h1b", "sponsor", "work permit"])
    is_inr_only = "lpa" in full_text or ("india" in location and not is_remote and not is_visa)

    if (is_remote or is_visa) and not is_inr_only:
        reason = f"Heuristic Match: Qlik role ({title}) matching skills and Remote/Visa criteria."
        return EvalResult(is_match=True, reason=reason)
    elif is_remote or is_visa:
        reason = f"Heuristic Match: Qlik role ({title}) with Remote/Visa opportunities."
        return EvalResult(is_match=True, reason=reason)
    else:
        reason = f"Heuristic Skip: Qlik role found but does not satisfy remote/visa location requirements."
        return EvalResult(is_match=False, reason=reason)

_use_heuristic_only = False

def evaluate_job(job_dict) -> EvalResult:
    """
    Evaluates whether a job matches Pradeep's profile and criteria.
    Checks DB cache first, then OpenRouter (free), then Groq, then heuristics.
    """
    global _use_heuristic_only

    job_id = job_dict.get("id") or db.generate_job_id(job_dict.get("title", ""), job_dict.get("company", ""), job_dict.get("url", ""))
    
    # 1. Check DB Cache
    cached = db.get_job(job_id)
    if cached and cached.get("eval_status") in ("matched", "skipped"):
        is_m = (cached["eval_status"] == "matched")
        return EvalResult(is_match=is_m, reason=cached["eval_reason"])

    title       = str(job_dict.get("title", "")).strip()
    company     = str(job_dict.get("company", "")).strip()
    location    = str(job_dict.get("location", "")).strip()
    description = str(job_dict.get("description", ""))[:3500].strip()

    # Pre-check: If Qlik is completely absent from text, skip immediately
    full_check_text = f"{title} {company} {location} {description}".lower()
    if not any(k in full_check_text for k in ["qlik", "qliksense", "qlikview"]):
        res = EvalResult(is_match=False, reason=f"Skip: Non-Qlik role ({title}).")
        db.update_job_eval(job_id, res.is_match, res.reason)
        return res

    if _use_heuristic_only or not description:
        res = evaluate_via_heuristics(job_dict)
        db.update_job_eval(job_id, res.is_match, res.reason)
        return res

    prompt = f"""You are an expert technical recruiter evaluating a job for candidate Pradeep Thallapelly.

CANDIDATE PROFILE:
{CANDIDATE_PROFILE}

JOB POSTING:
Title: {title}
Company: {company}
Location: {location}
Description:
{description}

TASK:
Evaluate if this job is a strong match for Pradeep.

STRICT MANDATORY RULE:
- The job MUST explicitly mention or require Qlik (Qlik Sense, QlikView, Qlik Cloud, QVD, NPrinting, Qlik Data Integration). REJECT generic Power BI, Tableau, Databricks, or DevOps jobs if Qlik is not included.

A job PASSES if:
1. It requires Qlik skills AND is fully remote (USD/GBP/EUR/AUD/CAD pay) OR explicitly offers visa sponsorship/relocation.

A job FAILS if:
- It does NOT require Qlik skills.
- It is on-site only in India with local INR salary.
- It requires US Citizenship or active security clearance (e.g. Secret, TS/SCI) that an Indian candidate living in India cannot hold.

Respond ONLY in strict JSON, no markdown:
{{"is_match": true/false, "reason": "One clear sentence explaining the decision."}}
"""

    eval_res = None
    # Try OpenRouter first
    if os.environ.get("OPENROUTER_API_KEY"):
        try:
            eval_res = evaluate_via_openrouter(prompt)
        except Exception as e:
            print(f"   [Evaluator] OpenRouter failed ({e}). Trying Groq...")

    # Groq fallback
    if eval_res is None:
        try:
            client = get_groq_client()
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            data = json.loads(content)
            eval_res = EvalResult(is_match=bool(data.get("is_match", False)), reason=str(data.get("reason", "No reason parsed.")))
        except Exception as e:
            print(f"   [Evaluator Warning] LLMs unavailable ({e}). Switching to fast Heuristic fallback.")
            _use_heuristic_only = True
            eval_res = evaluate_via_heuristics(job_dict)

    db.update_job_eval(job_id, eval_res.is_match, eval_res.reason)
    return eval_res

def filter_jobs(jobs_list, only_unnotified=True):
    """
    Evaluates raw jobs against Pradeep's match criteria.
    If only_unnotified is True, returns ONLY newly discovered matches that have not
    yet been alerted to the user in a previous daily report.
    """
    total = len(jobs_list)
    print(f"\n[Evaluator] Evaluating {total} jobs (DB Cache + LLM fallback)...")

    new_matches = []
    already_notified_count = 0

    for idx, job in enumerate(jobs_list):
        job_id = job.get("id") or db.generate_job_id(job.get("title", ""), job.get("company", ""), job.get("url", ""))
        job["id"] = job_id
        
        # Check if already notified in a prior daily email
        if only_unnotified and db.is_job_notified(job_id):
            already_notified_count += 1
            continue

        eval_res = evaluate_job(job)
        job['eval_reason'] = eval_res.reason

        if eval_res.is_match:
            new_matches.append(job)
            print(f"  [{idx+1}/{total}] ✅ NEW MATCH: {job.get('title')} @ {job.get('company')} — {eval_res.reason}")
        else:
            # Only print skip details if evaluated
            pass

    print(f"\n[Evaluator] Summary: {len(new_matches)} new matching jobs found today ({already_notified_count} previous matches deduplicated).")
    return new_matches
