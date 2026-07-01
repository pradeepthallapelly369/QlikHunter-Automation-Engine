import requests
import feedparser
from jobspy import scrape_jobs
import pandas as pd
from datetime import datetime, timedelta

def get_jobspy_jobs(query="Qlik Developer", location="Remote", limit=20):
    """
    Scrape major boards (LinkedIn, Indeed, Glassdoor, ZipRecruiter)
    using jobspy. Keep limit small to avoid aggressive bans.
    """
    print(f"[Scout] Searching {query} on major boards via jobspy...")
    try:
        jobs = scrape_jobs(
            site_name=["linkedin", "indeed", "glassdoor", "zip_recruiter"],
            search_term=query,
            location=location,
            results_wanted=limit,
            hours_old=24,  # Only jobs posted in the last 24h
            country_linkedin="worldwide",
            linkedin_fetch_description=True
        )
        if jobs is not None and not jobs.empty:
            # We enforce filling NaNs with empty string
            jobs = jobs.fillna("")
            return jobs.to_dict('records')
    except Exception as e:
        print(f"[Scout Error] Jobspy failed: {e}")
    return []

def get_remotive_jobs(query="qlik"):
    """
    Remotive API for pure remote tech jobs.
    """
    print(f"[Scout] Searching Remotive API for {query}...")
    url = f"https://remotive.com/api/remote-jobs?search={query}"
    # Remotive doesn't support an hours_old param easily, so we fetch and filter manually
    yesterday = datetime.now() - timedelta(hours=24)
    jobs = []
    try:
        resp = requests.get(url)
        if resp.status_code == 200:
            data = resp.json()
            for j in data.get("jobs", []):
                pub_date_str = j.get("publication_date", "")
                if pub_date_str:
                    pub_date = datetime.strptime(pub_date_str, "%Y-%m-%dT%H:%M:%S")
                    if pub_date >= yesterday:
                        jobs.append({
                            "title": j.get("title"),
                            "company": j.get("company_name"),
                            "location": "Remote Anywhere",
                            "job_url": j.get("url"),
                            "description": j.get("description")
                        })
    except Exception as e:
        print(f"[Scout Error] Remotive failed: {e}")
    return jobs

def get_upwork_jobs(query="qlik"):
    """
    Scrape Upwork RSS feed over recent jobs.
    Note: Upwork RSS might need specific tokens depending on access, but public RSS often works well.
    """
    print(f"[Scout] Searching Upwork RSS for {query}...")
    url = f"https://www.upwork.com/ab/feed/jobs/rss?q={query}&sort=recency"
    jobs = []
    try:
        feed = feedparser.parse(url)
        for entry in feed.entries[:10]:  # Just latest 10
            jobs.append({
                "title": entry.title,
                "company": "Upwork Client",
                "location": "Remote",
                "job_url": entry.link,
                "description": entry.summary
            })
    except Exception as e:
        print(f"[Scout Error] Upwork RSS failed: {e}")
    return jobs

def gather_all_jobs():
    """
    Combine all job collection into a standardized list.
    """
    all_jobs = []
    
    # jobspy is a DataFrame conversion, make sure it matches structure
    js_jobs = get_jobspy_jobs("Qlik", "Remote", 20)
    for j in js_jobs:
        all_jobs.append({
            "title": j.get("title", "Unknown Title"),
            "company": j.get("company", "Unknown Company"),
            "location": j.get("location", "Remote"),
            "url": j.get("job_url", ""),
            "description": j.get("description", ""),
            "source": "JobSpy"
        })
        
    rm_jobs = get_remotive_jobs("qlik")
    for j in rm_jobs:
        j["source"] = "Remotive"
        all_jobs.append(j)
        
    uw_jobs = get_upwork_jobs("qlik")
    for j in uw_jobs:
        j["source"] = "Upwork"
        # standardize url key
        j["url"] = j.pop("job_url", "")
        all_jobs.append(j)
        
    return all_jobs

if __name__ == "__main__":
    jobs = gather_all_jobs()
    print(f"Scouted {len(jobs)} total recent Qlik jobs.")
