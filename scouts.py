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
            site_name=["linkedin"],
            search_term=query,
            location=location,
            results_wanted=limit,
            hours_old=72,  # Expand window to 72 hours
            country_linkedin="usa",
            linkedin_fetch_description=True
        )
        if jobs is not None and not jobs.empty:
            # We enforce filling NaNs with empty string
            jobs = jobs.fillna("")
            return jobs.to_dict('records')
    except Exception as e:
        print(f"[Scout Error] Jobspy failed: {e}")
    return []

from urllib.parse import quote

def get_remotive_jobs(query="qlik"):
    """
    Remotive API for pure remote tech jobs.
    """
    print(f"[Scout] Searching Remotive API for {query}...")
    encoded_query = quote(query)
    url = f"https://remotive.com/api/remote-jobs?search={encoded_query}"
    # Remotive doesn't support an hours_old param easily, so we fetch and filter manually
    yesterday = datetime.now() - timedelta(hours=72)
    jobs = []
    try:
        resp = requests.get(url)
        if resp.status_code == 200:
            data = resp.json()
            for j in data.get("jobs", []):
                pub_date_str = j.get("publication_date", "")
                if pub_date_str:
                    try:
                        pub_date = datetime.strptime(pub_date_str, "%Y-%m-%dT%H:%M:%S")
                        if pub_date >= yesterday:
                            jobs.append({
                                "title": j.get("title"),
                                "company": j.get("company_name"),
                                "location": "Remote Anywhere",
                                "url": j.get("url"),
                                "description": j.get("description")
                            })
                    except Exception:
                        pass
    except Exception as e:
        print(f"[Scout Error] Remotive failed: {e}")
    return jobs

def get_upwork_jobs(query="qlik"):
    """
    Scrape Upwork RSS feed over recent jobs.
    """
    print(f"[Scout] Searching Upwork RSS for {query}...")
    encoded_query = quote(query)
    url = f"https://www.upwork.com/ab/feed/jobs/rss?q={encoded_query}&sort=recency"
    jobs = []
    try:
        feed = feedparser.parse(url)
        for entry in feed.entries[:10]:  # Just latest 10
            jobs.append({
                "title": getattr(entry, "title", "Upwork Job"),
                "company": "Upwork Client",
                "location": "Remote",
                "job_url": getattr(entry, "link", "#"),
                "description": getattr(entry, "summary", "")
            })
    except Exception as e:
        print(f"[Scout Error] Upwork RSS failed: {e}")
    return jobs

def gather_all_jobs():
    """
    Comprehensive job collection across all of Pradeep's target roles.
    Searches for Remote / Work-From-Anywhere / Visa Sponsorship roles matching his skills:
    Qlik Sense, BI Development, Analytics Engineering, Data Engineering, dbt, Power BI.
    All results are deduplicated by URL.
    """
    all_jobs = []
    seen_urls = set()

    # ── LinkedIn/JobSpy Searches ─────────────────────────────────────────────
    jobspy_queries = [
        "Qlik Sense Developer",
        "Qlik Developer Remote",
        "Business Intelligence Engineer Remote",
        "BI Developer Remote",
        "Analytics Engineer Remote",
        "Data Engineer Databricks Remote",
        "Power BI Developer Remote",
    ]

    for query in jobspy_queries:
        js_jobs = get_jobspy_jobs(query, "Remote", 5)
        for j in js_jobs:
            url = j.get("job_url") or j.get("url") or ""
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_jobs.append({
                    "title": j.get("title", "Unknown Title"),
                    "company": j.get("company", "Unknown Company"),
                    "location": j.get("location", "Remote"),
                    "url": url,
                    "description": j.get("description", ""),
                    "source": f"LinkedIn ({query})"
                })

    # ── Remotive API ──────────────────────────────────────────────────────────
    for query in ["qlik", "bi developer", "analytics engineer", "databricks"]:
        remotive_jobs = get_remotive_jobs(query)
        for j in remotive_jobs:
            url = j.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                j["source"] = f"Remotive ({query})"
                all_jobs.append(j)

    # ── Upwork RSS ───────────────────────────────────────────────────────────
    for query in ["qlik", "bi developer"]:
        upwork_jobs = get_upwork_jobs(query)
        for j in upwork_jobs:
            url = j.get("url") or j.get("job_url") or ""
            if url and url not in seen_urls:
                seen_urls.add(url)
                j["url"] = url
                j["source"] = f"Upwork ({query})"
                all_jobs.append(j)

    print(f"[Scout] Total unique jobs scouted across all sources: {len(all_jobs)}")
    return all_jobs

if __name__ == "__main__":
    jobs = gather_all_jobs()
    print(f"Scouted {len(jobs)} total recent jobs.")
