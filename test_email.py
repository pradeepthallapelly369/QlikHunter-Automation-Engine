import os
from dotenv import load_dotenv

load_dotenv()

from notifier import send_email

dummy_jobs = [
    {
        "title": "Senior Qlik Developer (Test Email)",
        "company": "DeepMind Corp",
        "location": "Remote (Anywhere)",
        "url": "https://remoteok.com/test",
        "eval_reason": "Passes all criteria: Fully remote and pays in USD.",
        "source": "Agent Test Bot"
    }
]

print("Sending test email using your credentials...")
send_email(dummy_jobs)
print("Done!")
