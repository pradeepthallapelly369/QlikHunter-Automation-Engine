import json
from scouts import gather_all_jobs

def list_jobs():
    raw_jobs = gather_all_jobs()
    print(f"\nFound {len(raw_jobs)} Qlik jobs globally (Before LLM verification):\n")
    for idx, j in enumerate(raw_jobs[:15]): # print top 15
        title = j.get('title', 'N/A')
        comp = j.get('company', 'N/A')
        loc = j.get('location', 'N/A')
        src = j.get('source', '')
        url = j.get('url', 'No Link')
        
        print(f"{idx+1}. {title} @ {comp} | Location: {loc} ({src})")
        print(f"   Link: {url}")
        print("-" * 50)

if __name__ == "__main__":
    list_jobs()
