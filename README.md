<div align="center">

# 🎯 QlikHunter: Autonomous Job Scouting & Fit Evaluation Engine

### *AI-Powered Multi-Portal Career Intelligence & Daily Automated Notification System*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![OpenRouter](https://img.shields.io/badge/OpenRouter-LLM%20Evaluation-7C3AED?style=for-the-badge)](https://openrouter.ai)
[![SMTP](https://img.shields.io/badge/Alerts-HTML%20Email%20Digest-red?style=for-the-badge)](https://github.com/pradeepthallapelly369/QlikHunter-Automation-Engine)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

</div>

---

## 📌 Project Overview

**QlikHunter** is an autonomous multi-platform job scouting and evaluation engine built for BI Engineers, Data Engineers, and Qlik Specialists. 

The pipeline automatically scrapes high-intent job postings across multiple global job portals (LinkedIn, Remotive, Upwork), runs multi-tier candidate fit evaluations using heuristic pattern matching and OpenRouter LLMs, and delivers scheduled daily HTML email summaries directly to the candidate's inbox.

---

## ⚡ Pipeline Architecture

```mermaid
flowchart TD
    Cron([⏰ Scheduled Cron / On-Demand]) --> Main[🐍 main.py Execution]
    
    subgraph Scouting Phase
        Main --> ScoutL[💼 LinkedIn Scout]
        Main --> ScoutR[🌐 Remotive Scout]
        Main --> ScoutU[🚀 Upwork Scout]
    end
    
    ScoutL & ScoutR & ScoutU --> RawJobs[(Raw Job Payload)]
    
    subgraph Evaluation & Filtering Phase
        RawJobs --> Heuristic[🔍 Heuristic Keyword & Experience Filter]
        Heuristic -->|Passed| LLMEval[🧠 OpenRouter LLM Fit Evaluation]
        LLMEval -->|Fit Score >= 75%| Matches[(High-Relevancy Matches)]
    end
    
    subgraph Alerting & Reporting Phase
        Matches --> Jinja[🎨 Jinja HTML Email Generator]
        Jinja --> SMTP[📧 SMTP Dispatcher / Daily Email Alert]
    end
```

---

## 🔑 Key Capabilities

- 🔍 **Multi-Portal Scraping**: Concurrent data acquisition from LinkedIn, Remotive, and Upwork APIs/pages.
- 🎯 **Dual-Stage Filtering**:
  - **Stage 1 (Heuristic)**: Hard filtering against titles, technologies (Qlik, dbt, Databricks, SQL), and location.
  - **Stage 2 (LLM Evaluation)**: OpenRouter-driven prompt scoring that analyzes role requirements against candidate profile parameters.
- ✉️ **Rich HTML Digest Notifications**: Responsive email template with direct apply links, match rationale, and urgency flags.
- 🚀 **Desktop Integration**: Includes a 1-click Linux desktop entry (`QlikHunter.desktop`) for instant on-demand job scouting runs.

---

## 🛠️ Installation & Setup

### 1. Clone & Environment Configuration

```bash
# Clone Repository
git clone https://github.com/pradeepthallapelly369/QlikHunter-Automation-Engine.git
cd QlikHunter

# Create Virtual Environment & Install Dependencies
python3 -m venv venv
source venv/bin/activate
# Note: Ensure openrouter, beautifulsoup4, requests, jinja2 are installed

# Configure Credentials
cp .env.example .env
# Edit .env with your OPENROUTER_API_KEY and SMTP credentials
```

### 2. Execution Modes

```bash
# Run Instant Job Scouting & Email Dispatch
python3 main.py

# Run Daily Automated Cron Job
chmod +x run_daily.sh
./run_daily.sh

# Launch Web Dashboard UI
chmod +x launch_app.sh
./launch_app.sh
```

---

## 👤 Author

**Pradeep Thallapelly**  
*Senior AI & Data Engineer / AI Technical Lead*  
- 💼 **LinkedIn**: [linkedin.com/in/pradeep-thallapelly-890b17312](https://linkedin.com/in/pradeep-thallapelly-890b17312)  
- 📧 **Email**: [pradeep.thallapelly369@outlook.com](mailto:pradeep.thallapelly369@outlook.com)  
- 🐙 **GitHub**: [@pradeepthallapelly369](https://github.com/pradeepthallapelly369)

