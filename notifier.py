import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import asyncio
import db

try:
    from telegram import Bot
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False

def save_local_markdown(jobs, recent_jobs=None):
    """Save matched jobs to a dated Markdown report file."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"qlick_jobs_{date_str}.md"

    report_jobs = jobs
    if not report_jobs:
        today_notified = [j for j in db.get_today_matches() if j.get('notified_at') and j.get('notified_at') >= f"{date_str} 15:55:00"]
        if today_notified:
            report_jobs = today_notified

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"# 🎯 QlikHunter Daily Report — {date_str}\n\n")
        if report_jobs:
            f.write(f"**{len(report_jobs)} matching jobs** found today based on your criteria (Remote / Visa Sponsorship, Foreign Currency Pay).\n\n")
        else:
            f.write("**0 brand new matching jobs** found today. You are fully up to date!\n\n")
        f.write("---\n\n")

        for i, job in enumerate(report_jobs, 1):
            f.write(f"## {i}. {job.get('title')} — {job.get('company')}\n")
            f.write(f"- **Location/Source:** {job.get('location', 'Remote')} ({job.get('source', 'Job Board')})\n")
            f.write(f"- **Posted Date:** {job.get('date_posted', date_str)}\n")
            f.write(f"- **Apply:** [{job.get('url', '#')}]({job.get('url', '#')})\n")
            f.write(f"- **AI Match Reason:** {job.get('eval_reason', 'N/A')}\n\n")

        if not report_jobs and recent_jobs:
            f.write("\n### 📌 Still Active Recent Matches (Past 3 Days)\n\n")
            for j in recent_jobs:
                f.write(f"- [{j.get('title')} @ {j.get('company')}]({j.get('url')}) — *{j.get('location')}* (Discovered: {j.get('date_posted')})\n")

    print(f"[Notifier] Saved report → {filename}")
    return filename

def build_html_email(jobs, date_str, recent_jobs=None):
    """Build a clean, modern HTML email body."""
    cards = ""
    for i, job in enumerate(jobs, 1):
        title   = job.get('title', 'N/A')
        company = job.get('company', 'N/A')
        loc     = job.get('location', 'Remote')
        source  = job.get('source', 'Job Board')
        url     = job.get('url', '#')
        reason  = job.get('eval_reason', 'N/A')
        posted  = job.get('date_posted', date_str)

        cards += f"""
        <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;
                    padding:20px 24px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,0.05);">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
            <span style="background:#1a56db;color:white;border-radius:50%;
                         width:28px;height:28px;display:inline-flex;align-items:center;
                         justify-content:center;font-size:13px;font-weight:700;">{i}</span>
            <h3 style="margin:0;font-size:16px;color:#1e293b;">{title}</h3>
          </div>
          <p style="margin:0 0 4px;font-size:14px;color:#64748b;">
            🏢 <strong>{company}</strong> &nbsp;|&nbsp; 📍 {loc} &nbsp;|&nbsp; 📅 Posted: {posted}
          </p>
          <p style="margin:0 0 10px;font-size:12px;color:#94a3b8;">Source: {source}</p>
          <p style="margin:0 0 14px;font-size:14px;color:#334155;
                    background:#f1f5f9;padding:10px 14px;border-radius:6px;
                    border-left:3px solid #1a56db;">
            🤖 <em>{reason}</em>
          </p>
          <a href="{url}" target="_blank" rel="noopener noreferrer"
             style="display:inline-block;background:#1a56db;color:white;
                    text-decoration:none;padding:8px 18px;border-radius:6px;
                    font-size:13px;font-weight:600;">Apply / View Job →</a>
        </div>"""

    no_match_msg = ""
    if not jobs:
        recent_html = ""
        if recent_jobs:
            recent_html = "<div style='margin-top:20px;text-align:left;background:#f8fafc;padding:16px;border-radius:8px;border:1px solid #e2e8f0;'><strong style='color:#334155;'>📌 Still Active Opportunities (Past 3 Days):</strong><ul style='margin:10px 0 0 20px;padding:0;color:#64748b;font-size:13px;'>"
            for rj in recent_jobs[:4]:
                recent_html += f"<li style='margin-bottom:6px;'><a href='{rj.get('url')}' style='color:#1a56db;text-decoration:none;font-weight:600;'>{rj.get('title')}</a> @ {rj.get('company')} ({rj.get('location')})</li>"
            recent_html += "</ul></div>"

        no_match_msg = f"""
        <div style="text-align:center;padding:36px 20px;background:#ffffff;border-radius:10px;border:1px solid #e2e8f0;margin-bottom:16px;">
          <p style="font-size:40px;margin:0 0 8px;">☕</p>
          <h3 style="margin:0 0 6px;color:#1e293b;font-size:17px;">You're All Caught Up!</h3>
          <p style="margin:0;font-size:14px;color:#64748b;">No brand new matching Qlik roles were posted in the last 24 hours.</p>
          <p style="margin:6px 0 0;font-size:12px;color:#94a3b8;">Zero stale duplicates were re-sent. Next automated scan is scheduled tomorrow.</p>
          {recent_html}
        </div>"""

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f8fafc;font-family:'Segoe UI',Arial,sans-serif;">
  <div style="max-width:640px;margin:0 auto;padding:24px 16px;">

    <!-- Header -->
    <div style="background:linear-gradient(135deg,#1a56db 0%,#7c3aed 100%);
                border-radius:12px;padding:26px 30px;margin-bottom:20px;color:white;">
      <h1 style="margin:0 0 4px;font-size:22px;">🎯 QlikHunter Daily Report</h1>
      <p style="margin:0;opacity:0.85;font-size:13px;">{date_str} &nbsp;•&nbsp; Hunting for Pradeep Thallapelly</p>
    </div>

    <!-- Summary badge -->
    <div style="text-align:center;margin-bottom:20px;">
      <span style="background:{'#dcfce7' if jobs else '#f1f5f9'};
                   color:{'#166534' if jobs else '#475569'};
                   padding:9px 20px;border-radius:999px;font-size:14px;font-weight:700;
                   border:1px solid {'#bbf7d0' if jobs else '#cbd5e1'};">
        {'✅ ' + str(len(jobs)) + ' New Job' + ('s' if len(jobs)!=1 else '') + ' Found Today!' if jobs else '☕ 0 New Matches Today'}
      </span>
    </div>

    <!-- Job cards or no-match message -->
    {cards or no_match_msg}

    <!-- Criteria reminder -->
    <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:10px;
                padding:14px 18px;margin-top:20px;font-size:13px;color:#1e40af;">
      <strong>🎯 Hunt Criteria:</strong><br>
      Remote / Worldwide (USD/GBP/EUR pay) &nbsp;<strong>OR</strong>&nbsp; Visa Sponsorship for relocation<br>
      <strong>Core Skills:</strong> Qlik Sense · QlikView · Qlik Cloud · Power BI · Databricks · dbt · SQL
    </div>

    <!-- Footer -->
    <p style="text-align:center;font-size:12px;color:#94a3b8;margin-top:20px;">
      Powered by QlikHunter 🤖 &nbsp;|&nbsp; Verified Fresh Sources: LinkedIn · Indeed · Remote Boards<br>
      Automated daily scan running at 8:00 AM IST
    </p>
  </div>
</body>
</html>"""
    return html

def send_email(jobs):
    """Send HTML email report with matched jobs."""
    sender_email  = os.environ.get("SMTP_EMAIL")
    sender_pass   = os.environ.get("SMTP_APP_PASSWORD")
    target_email  = os.environ.get("TARGET_EMAIL")

    if not all([sender_email, sender_pass, target_email]):
        print("[Notifier] Missing email config — skipping email.")
        return

    date_str = datetime.now().strftime("%Y-%m-%d")
    recent_jobs = db.get_recent_matches(days=3, limit=5) if not jobs else []

    subject = (f"🎯 QlikHunter: {len(jobs)} New Match{'es' if len(jobs)!=1 else ''} Found — {date_str}"
               if jobs else f"🎯 QlikHunter: 0 New Matches Today — {date_str}")

    html_body = build_html_email(jobs, date_str, recent_jobs=recent_jobs)

    # Plain text fallback
    plain = f"QlikHunter Report {date_str}\n\nFound {len(jobs)} new matching jobs today.\n\n"
    for i, job in enumerate(jobs, 1):
        plain += f"{i}. {job.get('title')} @ {job.get('company')}\n"
        plain += f"   Location: {job.get('location')} | Source: {job.get('source')}\n"
        plain += f"   Link: {job.get('url')}\n"
        plain += f"   Reason: {job.get('eval_reason')}\n\n"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = sender_email
    msg["To"]      = target_email
    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(sender_email, sender_pass)
            smtp.send_message(msg)
        print(f"[Notifier] ✅ HTML email sent → {target_email}")
        
        # Mark notified in database so they are never re-alerted
        if jobs:
            job_ids = [j["id"] for j in jobs if j.get("id")]
            db.mark_jobs_notified(job_ids)
            print(f"[Notifier] Marked {len(job_ids)} jobs as notified in history database.")
    except Exception as e:
        print(f"[Notifier Error] Email failed: {e}")

async def send_telegram_async(jobs):
    if not TELEGRAM_AVAILABLE:
        return
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id   = os.environ.get("TELEGRAM_CHAT_ID")

    if not all([bot_token, chat_id]):
        print("[Notifier] Missing Telegram config — skipping Telegram.")
        return

    bot      = Bot(token=bot_token)
    date_str = datetime.now().strftime("%Y-%m-%d")

    if not jobs:
        await bot.send_message(chat_id=chat_id,
            text=f"☕ *QlikHunter* ({date_str}): You're all caught up! 0 new matching roles today.",
            parse_mode="Markdown")
        return

    intro = f"🎯 *QlikHunter Report* — {date_str}\n✅ *{len(jobs)} new job(s) found!*\n"
    await bot.send_message(chat_id=chat_id, text=intro, parse_mode="Markdown")

    for job in jobs[:10]:
        text  = f"*{job.get('title')}* @ {job.get('company')}\n"
        text += f"_{job.get('source')} | {job.get('location')}_\n\n"
        text += f"🤖 *Why:* {job.get('eval_reason')}\n\n"
        text += f"🔗 [Apply Here]({job.get('url')})"
        try:
            await bot.send_message(chat_id=chat_id, text=text,
                                   parse_mode="Markdown", disable_web_page_preview=True)
        except Exception as e:
            print(f"[Notifier Error] Telegram message failed: {e}")

def send_telegram(jobs):
    asyncio.run(send_telegram_async(jobs))

def notify_all(jobs):
    """Dispatch all notifications."""
    recent_jobs = db.get_recent_matches(days=3, limit=5) if not jobs else []
    save_local_markdown(jobs, recent_jobs=recent_jobs)
    send_email(jobs)
    send_telegram(jobs)
