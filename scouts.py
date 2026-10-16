"""
Enhanced QlikHunter Scouts — Fast, Multi-Country, High-Yield Qlik Job Scanner
Gathers genuine Qlik Sense, QlikView, Qlik Cloud, and Qlik-to-PowerBI migration roles
from LinkedIn, Indeed, and top remote developer boards.
"""
import os
import time
import random
import logging
import hashlib
import requests
import feedparser
from datetime import datetime, timedelta
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor, as_completed
from jobspy import scrape_jobs

import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("QlikHunter")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

def _job_hash(title, company, url=""):
    raw = f"{str(title).lower().strip()}|{str(company).lower().strip()}|{str(url).strip()}"
    return hashlib.md5(raw.encode()).hexdigest()

def normalize_job(j, default_source="Scout"):
    """Normalizes job dictionaries across JobSpy and API sources."""
    # Robust URL resolution - prioritize direct link, then standard job_url, url, link
    raw_url = j.get("job_url_direct") or j.get("job_url") or j.get("url") or j.get("link") or ""
    url = str(raw_url).strip()
    if url.lower() in ("nan", "none", "#", ""):
        url = ""

    title = str(j.get("title", "")).strip()
    company = str(j.get("company", "")).strip()

    # Clean location
    loc = str(j.get("location", "")).strip()
    if not loc or loc.lower() in ("nan", "none"):
        loc_parts = [str(j.get(k, "")).strip() for k in ["city", "state", "country"] if j.get(k) and str(j.get(k)).lower() not in ("nan", "none")]
        loc = ", ".join(loc_parts) if loc_parts else "Remote"

    # Clean date
    raw_date = str(j.get("date_posted", "")).strip()
    if not raw_date or raw_date.lower() in ("nan", "none"):
        raw_date = datetime.now().strftime("%Y-%m-%d")
    elif len(raw_date) > 10:
        raw_date = raw_date[:10]

    source = str(j.get("source", "")).strip() or default_source
    salary = str(j.get("salary", "") or "")
    if salary.lower() in ("nan", "none"):
        salary = ""

    description = str(j.get("description", "") or "")
    if description.lower() in ("nan", "none"):
        description = ""

    job_id = _job_hash(title, company, url)

    return {
        "id": job_id,
        "title": title,
        "company": company,
        "location": loc,
        "url": url,
        "job_url": url,
        "source": source,
        "salary": salary,
        "description": description,
        "date_posted": raw_date,
        "date": raw_date,
    }

# ═══════════════════════════════════════════════════════════════════════════════
# JOBSPY — LinkedIn & Indeed Parallel Multi-Country Scraper
# ═══════════════════════════════════════════════════════════════════════════════

def scrape_jobspy_worker(cfg):
    """Executes a single targeted JobSpy scrape for a given site/country/query."""
    site, country_name, query, is_remote, country_indeed, country_linkedin, hours_old = cfg
    
    # Slight randomized jitter to avoid lockstep concurrency
    time.sleep(random.uniform(0.1, 0.4))
    
    kwargs = {
        "site_name": [site],
        "search_term": query,
        "results_wanted": 15,
        "is_remote": is_remote,
        "hours_old": hours_old,
    }
    if site == "linkedin":
        kwargs["country_linkedin"] = country_linkedin
        kwargs["linkedin_fetch_description"] = False  # Faster, basic description is sufficient for pre-eval
    elif site == "indeed":
        kwargs["country_indeed"] = country_indeed

    try:
        t0 = time.time()
        jobs_df = scrape_jobs(**kwargs)
        dur = round(time.time() - t0, 1)
        if jobs_df is not None and not jobs_df.empty:
            jobs_df = jobs_df.fillna("")
            records = jobs_df.to_dict("records")
            results = []
            for r in records:
                r["source"] = f"JobSpy-{site.title()}({country_name})"
                norm = normalize_job(r, default_source=f"JobSpy-{site.title()}")
                if norm["url"]:
                    results.append(norm)
            logger.info(f"  ✅ [JobSpy] {site.title()}({country_name}) '{query}': {len(results)} jobs ({dur}s)")
            return results
    except Exception as e:
        logger.warning(f"  ⚠️ [JobSpy] {site.title()}({country_name}) '{query}' failed: {e}")
    return []

def scrape_jobspy_all(hours_old=72, max_workers=6):
    """Parallel multi-country scan of LinkedIn and Indeed."""
    logger.info(f"📡 Phase 1: Parallel JobSpy (LinkedIn & Indeed, last {hours_old}h)...")
    
    # High-yield target configurations
    configs = [
        # USA
        ("linkedin", "USA", "Qlik Sense", True, None, "usa", hours_old),
        ("linkedin", "USA", "Qlik Developer", True, None, "usa", hours_old),
        ("linkedin", "USA", "Qlik Migration", True, None, "usa", hours_old),
        ("indeed", "USA", "Qlik Sense", True, "usa", None, hours_old),
        ("indeed", "USA", "Qlik Developer", True, "usa", None, hours_old),
        # UK
        ("linkedin", "UK", "Qlik Sense", True, None, "united kingdom", hours_old),
        ("linkedin", "UK", "Qlik Developer", True, None, "united kingdom", hours_old),
        ("indeed", "UK", "Qlik", True, "uk", None, hours_old),
        # Germany / EU
        ("linkedin", "Germany", "Qlik", True, None, "germany", hours_old),
        ("indeed", "Germany", "Qlik", True, "germany", None, hours_old),
        # Canada
        ("linkedin", "Canada", "Qlik", True, None, "canada", hours_old),
        ("indeed", "Canada", "Qlik", True, "canada", None, hours_old),
        # Netherlands & Australia
        ("linkedin", "Netherlands", "Qlik", True, None, "netherlands", hours_old),
        ("linkedin", "Australia", "Qlik", True, None, "australia", hours_old),
        # UAE
        ("linkedin", "UAE", "Qlik", True, None, "united arab emirates", hours_old),
        # India (Remote / Global / Visa contracts)
        ("linkedin", "India", "Qlik Sense Remote", True, None, "india", hours_old),
        ("indeed", "India", "Qlik Remote", True, "india", None, hours_old),
    ]

    all_jobs = []
    seen_hashes = set()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_cfg = {executor.submit(scrape_jobspy_worker, cfg): cfg for cfg in configs}
        for future in as_completed(future_to_cfg):
            try:
                batch = future.result()
                for j in batch:
                    h = j["id"]
                    if h not in seen_hashes:
                        seen_hashes.add(h)
                        all_jobs.append(j)
            except Exception as e:
                logger.error(f"Worker exception: {e}")

    logger.info(f"  🏁 JobSpy Phase Complete: {len(all_jobs)} unique fresh jobs gathered.")
    return all_jobs

# ═══════════════════════════════════════════════════════════════════════════════
# FAST DIRECT APIS & RSS FEEDS (Strict Qlik Queries Only)
# ═══════════════════════════════════════════════════════════════════════════════

def get_remoteok_jobs():
    """Scrape RemoteOK strictly for Qlik roles."""
    jobs = []
    try:
        resp = requests.get("https://remoteok.com/api", headers=HEADERS, timeout=12)
        if resp.status_code == 200:
            data = resp.json()
            for item in data:
                if not isinstance(item, dict):
                    continue
                title = str(item.get("position", ""))
                company = str(item.get("company", ""))
                tags = [str(t).lower() for t in item.get("tags", [])]
                desc = str(item.get("description", ""))
                full_text = f"{title} {' '.join(tags)} {desc}".lower()

                # STRICT: Must mention Qlik
                if any(k in full_text for k in ["qlik", "qliksense", "qlikview"]):
                    url = item.get("url") or f"https://remoteok.com/remote-jobs/{item.get('id', '')}"
                    salary = item.get("salary_min", "")
                    sal_str = f"{item.get('currency', 'USD')} {salary} - {item.get('salary_max', '')}" if salary else ""
                    norm = normalize_job({
                        "title": title,
                        "company": company,
                        "location": item.get("location", "Worldwide Remote"),
                        "url": url,
                        "description": desc[:3000],
                        "salary": sal_str,
                        "source": "RemoteOK",
                        "date_posted": datetime.now().strftime("%Y-%m-%d")
                    }, default_source="RemoteOK")
                    if norm["url"]:
                        jobs.append(norm)
    except Exception as e:
        logger.debug(f"[RemoteOK] {e}")
    return jobs

def get_himalayas_jobs():
    """Scrape Himalayas strictly for Qlik roles."""
    jobs = []
    try:
        url = "https://himalayas.app/jobs/api?limit=30&search=qlik"
        resp = requests.get(url, headers=HEADERS, timeout=12)
        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("jobs", []):
                title = item.get("title", "")
                desc = item.get("description", "")
                full_text = f"{title} {desc}".lower()
                if any(k in full_text for k in ["qlik", "qliksense", "qlikview"]):
                    app_url = item.get("applicationLink") or item.get("url") or ""
                    norm = normalize_job({
                        "title": title,
                        "company": item.get("companyName", "N/A"),
                        "location": "Remote",
                        "url": app_url,
                        "description": desc[:3000],
                        "source": "Himalayas",
                        "date_posted": datetime.now().strftime("%Y-%m-%d")
                    }, default_source="Himalayas")
                    if norm["url"]:
                        jobs.append(norm)
    except Exception as e:
        logger.debug(f"[Himalayas] {e}")
    return jobs

def get_arbeitnow_jobs():
    """Scrape Arbeitnow strictly for Qlik roles."""
    jobs = []
    try:
        url = "https://www.arbeitnow.com/api/job-board-api"
        resp = requests.get(url, headers=HEADERS, timeout=12)
        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("data", []):
                title = item.get("title", "")
                desc = item.get("description", "")
                tags = item.get("tags", [])
                full_text = f"{title} {' '.join(tags)} {desc}".lower()
                if any(k in full_text for k in ["qlik", "qliksense", "qlikview"]):
                    norm = normalize_job({
                        "title": title,
                        "company": item.get("company_name", "N/A"),
                        "location": item.get("location", "EU Remote"),
                        "url": item.get("url", ""),
                        "description": desc[:3000],
                        "source": "Arbeitnow",
                        "date_posted": datetime.now().strftime("%Y-%m-%d")
                    }, default_source="Arbeitnow")
                    if norm["url"]:
                        jobs.append(norm)
    except Exception as e:
        logger.debug(f"[Arbeitnow] {e}")
    return jobs

def get_weworkremotely_jobs():
    """Scrape WeWorkRemotely RSS feed strictly for Qlik roles."""
    jobs = []
    feed_url = "https://weworkremotely.com/categories/remote-programming-jobs.rss"
    try:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries[:30]:
            title = getattr(entry, "title", "")
            desc = getattr(entry, "summary", "")
            full_text = f"{title} {desc}".lower()
            if any(k in full_text for k in ["qlik", "qliksense", "qlikview"]):
                norm = normalize_job({
                    "title": title,
                    "company": getattr(entry, "author", "WeWorkRemotely"),
                    "location": "Worldwide Remote",
                    "url": getattr(entry, "link", ""),
                    "description": desc[:3000],
                    "source": "WeWorkRemotely",
                    "date_posted": datetime.now().strftime("%Y-%m-%d")
                }, default_source="WeWorkRemotely")
                if norm["url"]:
                    jobs.append(norm)
    except Exception as e:
        logger.debug(f"[WeWorkRemotely] {e}")
    return jobs

# ═══════════════════════════════════════════════════════════════════════════════
# MASTER GATHER FUNCTION
# ═══════════════════════════════════════════════════════════════════════════════

def gather_all_qlik_jobs(hours_old=72, max_workers=6):
    """
    Master function:
    1. Runs fast multi-threaded JobSpy across LinkedIn and Indeed.
    2. Runs fast API checks (RemoteOK, Himalayas, Arbeitnow, WeWorkRemotely).
    3. Completely avoids fake/mock curated roles.
    4. Records all discovered jobs into hunter_history.db.
    5. Returns deduplicated list of raw jobs.
    """
    logger.info("=" * 70)
    logger.info("🔍 QlikHunter — Multi-Source Fresh Job Scan Starting")
    logger.info(f"Targeting active roles posted in the last {hours_old}h")
    logger.info("=" * 70)

    all_jobs = []
    seen_hashes = set()

    # 1. JobSpy parallel scan
    jobspy_jobs = scrape_jobspy_all(hours_old=hours_old, max_workers=max_workers)
    for j in jobspy_jobs:
        h = j["id"]
        if h not in seen_hashes:
            seen_hashes.add(h)
            all_jobs.append(j)

    # 2. Fast API / RSS sources in parallel
    logger.info("📡 Phase 2: Remote developer boards API scan...")
    fast_sources = [
        ("RemoteOK", get_remoteok_jobs),
        ("Himalayas", get_himalayas_jobs),
        ("Arbeitnow", get_arbeitnow_jobs),
        ("WeWorkRemotely", get_weworkremotely_jobs),
    ]

    with ThreadPoolExecutor(max_workers=4) as executor:
        future_to_name = {executor.submit(fn): name for name, fn in fast_sources}
        for future in as_completed(future_to_name):
            name = future_to_name[future]
            try:
                batch = future.result()
                count = 0
                for j in batch:
                    h = j["id"]
                    if h not in seen_hashes:
                        seen_hashes.add(h)
                        all_jobs.append(j)
                        count += 1
                logger.info(f"  ✅ {name}: {count} jobs")
            except Exception as e:
                logger.debug(f"  ⚠️ {name}: {e}")

    # 3. Persist all discovered jobs into database
    logger.info(f"💾 Recording {len(all_jobs)} raw jobs into history database...")
    for j in all_jobs:
        db.record_job(j)

    logger.info("=" * 70)
    logger.info(f"🎯 Total unique raw Qlik jobs discovered: {len(all_jobs)}")
    logger.info("=" * 70)

    return all_jobs

if __name__ == "__main__":
    t0 = time.time()
    jobs = gather_all_qlik_jobs()
    print(f"\nExecution finished in {round(time.time() - t0, 1)}s. Total raw jobs: {len(jobs)}")
    for i, j in enumerate(jobs[:10], 1):
        print(f"  {i}. {j['title']} @ {j['company']} ({j['location']})")
        print(f"     URL: {j['url']} | Source: {j['source']} | Date: {j['date_posted']}")
