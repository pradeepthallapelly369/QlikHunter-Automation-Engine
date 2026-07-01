import os
from dotenv import load_dotenv

# Load env vars before importing others
load_dotenv()

from scouts import gather_all_jobs
from evaluator import filter_jobs
from notifier import notify_all

def run_agent():
    print("=" * 40)
    print("🚀 Starting Qlik Hunter Agent")
    print("=" * 40)
    
    # 1. Scout for raw jobs
    raw_jobs = gather_all_jobs()
    if not raw_jobs:
        print("[Main] No jobs found from any source today. Exiting.")
        return
        
    # 2. Evaluate against criteria (Visa / Remote / Currency)
    matched_jobs = filter_jobs(raw_jobs)
    
    # 3. Deliver notifications
    if matched_jobs:
        notify_all(matched_jobs)
    else:
        print("[Main] Zero jobs passed the strict requirements today.")

if __name__ == "__main__":
    # Standard safeguard
    if not os.environ.get("GROQ_API_KEY"):
        print("[FATAL] GROQ_API_KEY is not set. Job evaluation cannot proceed.")
        print("Please copy .env.example to .env and fill in your keys.")
        exit(1)
        
    run_agent()
    print("=" * 40)
    print("✅ Finished.")
