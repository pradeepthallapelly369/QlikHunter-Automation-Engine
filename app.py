import os
import sys
import glob
import json
import subprocess
import threading
from datetime import datetime
from flask import Flask, render_template, jsonify, request, Response

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "hunter.log")

# Global state tracking for on-demand job hunt
hunt_state = {
    "is_running": False,
    "current_step": "Idle",
    "logs": [],
    "last_run": None,
    "last_exit_code": None
}

def load_latest_report():
    """Find and parse the most recent qlick_jobs_*.md file."""
    files = sorted(glob.glob(os.path.join(BASE_DIR, "qlick_jobs_*.md")), reverse=True)
    if not files:
        return None, []
    
    filepath = files[0]
    filename = os.path.basename(filepath)
    
    jobs = []
    current_job = None
    
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
            for line in lines:
                line = line.strip()
                if line.startswith("## "):
                    if current_job:
                        jobs.append(current_job)
                    # Example line: ## 1. Senior Qlik Developer — Acme Corp
                    title_part = line[3:].strip()
                    if " — " in title_part:
                        idx_title, company = title_part.split(" — ", 1)
                        if ". " in idx_title:
                            title = idx_title.split(". ", 1)[1]
                        else:
                            title = idx_title
                    else:
                        title = title_part
                        company = "N/A"
                    
                    current_job = {
                        "title": title,
                        "company": company,
                        "location": "Remote",
                        "source": "N/A",
                        "url": "#",
                        "eval_reason": ""
                    }
                elif current_job and line.startswith("- **Posted Date:**"):
                    current_job["date_posted"] = line.replace("- **Posted Date:**", "").strip()
                elif current_job and line.startswith("- **Location/Source:**"):
                    # - **Location/Source:** Remote (LinkedIn (Qlik Sense Developer))
                    val = line.replace("- **Location/Source:**", "").strip()
                    current_job["location"] = val
                elif current_job and line.startswith("- **Apply:**"):
                    # - **Apply:** [http...](http...)
                    if "](" in line:
                        url = line.split("](", 1)[1].rstrip(")")
                        current_job["url"] = url
                elif current_job and line.startswith("- **AI Match Reason:**"):
                    val = line.replace("- **AI Match Reason:**", "").strip()
                    current_job["eval_reason"] = val
                    
            if current_job:
                jobs.append(current_job)
    except Exception as e:
        print(f"Error reading report {filepath}: {e}")
        
    return filename, jobs

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/jobs")
def get_jobs():
    filename, jobs = load_latest_report()
    return jsonify({
        "report_file": filename,
        "total": len(jobs),
        "jobs": jobs
    })

@app.route("/api/reports")
def list_reports():
    files = sorted(glob.glob(os.path.join(BASE_DIR, "qlick_jobs_*.md")), reverse=True)
    report_list = []
    for f in files:
        bname = os.path.basename(f)
        mtime = datetime.fromtimestamp(os.path.getmtime(f)).strftime("%Y-%m-%d %H:%M:%S")
        report_list.append({"filename": bname, "modified": mtime})
    return jsonify({"reports": report_list})

@app.route("/api/reports/<filename>")
def get_report_detail(filename):
    # Sanitize filename
    filename = os.path.basename(filename)
    filepath = os.path.join(BASE_DIR, filename)
    if not os.path.exists(filepath) or not filename.startswith("qlick_jobs_"):
        return jsonify({"error": "Report not found"}), 404
    
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    return jsonify({"filename": filename, "content": content})

def run_hunt_process():
    global hunt_state
    hunt_state["is_running"] = True
    hunt_state["current_step"] = "Scouting & Evaluating Jobs..."
    hunt_state["logs"] = ["🚀 Starting QlikHunter execution..."]
    
    try:
        sh_path = os.path.join(BASE_DIR, "run_daily.sh")
        process = subprocess.Popen(
            [sh_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=BASE_DIR
        )
        
        for line in iter(process.stdout.readline, ''):
            clean_line = line.strip()
            if clean_line:
                hunt_state["logs"].append(clean_line)
                if "[Scout]" in clean_line:
                    hunt_state["current_step"] = clean_line
                elif "[Evaluator]" in clean_line:
                    hunt_state["current_step"] = clean_line
                elif "[Notifier]" in clean_line:
                    hunt_state["current_step"] = clean_line
                    
        process.stdout.close()
        return_code = process.wait()
        
        hunt_state["last_exit_code"] = return_code
        hunt_state["last_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if return_code == 0:
            hunt_state["current_step"] = "Finished successfully! Report & Email sent."
        else:
            hunt_state["current_step"] = f"Finished with exit code {return_code}"
    except Exception as e:
        hunt_state["logs"].append(f"❌ Exception during run: {e}")
        hunt_state["current_step"] = f"Error: {e}"
    finally:
        hunt_state["is_running"] = False

@app.route("/api/run-hunt", methods=["POST"])
def trigger_hunt():
    global hunt_state
    if hunt_state["is_running"]:
        return jsonify({"status": "already_running", "message": "Hunt is already in progress!"}), 400
    
    thread = threading.Thread(target=run_hunt_process)
    thread.daemon = True
    thread.start()
    
    return jsonify({"status": "started", "message": "Job hunt initiated!"})

@app.route("/api/hunt-status")
def hunt_status():
    return jsonify(hunt_state)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print(f"🚀 Starting QlikHunter Web Dashboard on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)
