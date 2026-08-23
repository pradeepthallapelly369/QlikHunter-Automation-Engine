import os
from dotenv import load_dotenv

# Load env vars before importing others
load_dotenv()

from scouts import gather_all_qlik_jobs
from evaluator import filter_jobs
from notifier import notify_all

def run_agent():
    print("=" * 40)
    print("🚀 Starting Qlik Hunter Agent (Enhanced)")
    print("=" * 40)

    # 1. Scout for raw jobs from all sources
    raw_jobs = gather_all_qlik_jobs()
    if not raw_jobs:
        print("[Main] No raw jobs found today. Sending daily report for 0 matches.")
        notify_all([])
        return
        
    # 2. Evaluate against criteria (Visa / Remote / Currency)
    matched_jobs = filter_jobs(raw_jobs)
    
    # 3. Always deliver notifications so daily emails are guaranteed
    notify_all(matched_jobs)

if __name__ == "__main__":
    if not os.environ.get("GROQ_API_KEY") and not os.environ.get("OPENROUTER_API_KEY"):
        print("[Warning] Neither GROQ_API_KEY nor OPENROUTER_API_KEY found. Proceeding with heuristic evaluator.")
        
    run_agent()
    print("=" * 40)
    print("✅ Finished.")
