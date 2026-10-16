import os
import sys
from dotenv import load_dotenv

# Load env vars before importing others
load_dotenv()

from scouts import gather_all_qlik_jobs
from evaluator import filter_jobs
from notifier import notify_all

def run_agent():
    print("=" * 50)
    print("🚀 Starting Qlik Hunter Engine (Deduplicated & Fresh)")
    print("=" * 50)

    # 1. Scout for raw jobs from verified sources (LinkedIn, Indeed, Remote APIs)
    raw_jobs = gather_all_qlik_jobs(hours_old=72)
    if not raw_jobs:
        print("[Main] 0 raw jobs found. Sending daily report.")
        notify_all([])
        return
        
    # 2. Evaluate against criteria (Visa / Remote / Currency)
    # only_unnotified=True ensures we NEVER send jobs already notified in prior days
    new_matched_jobs = filter_jobs(raw_jobs, only_unnotified=True)
    
    # 3. Deliver notification report (Markdown + Email + Telegram)
    notify_all(new_matched_jobs)

if __name__ == "__main__":
    if not os.environ.get("GROQ_API_KEY") and not os.environ.get("OPENROUTER_API_KEY"):
        print("[Warning] Neither GROQ_API_KEY nor OPENROUTER_API_KEY found. Proceeding with heuristic evaluator.")
        
    run_agent()
    print("=" * 50)
    print("✅ Finished.")
