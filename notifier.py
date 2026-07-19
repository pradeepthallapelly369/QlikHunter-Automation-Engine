import os
import smtplib
from email.message import EmailMessage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import asyncio

try:
    from telegram import Bot
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False

def save_local_markdown(jobs):
    """Save matched jobs to a dated Markdown report file."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"qlick_jobs_{date_str}.md"

    with open(filename, 'w') as f:
        f.write(f"# 🎯 QlikHunter Daily Report — {date_str}\n\n")
        f.write(f"**{len(jobs)} matching jobs** found today based on your criteria (Remote / Visa Sponsorship, Foreign Currency Pay).\n\n")
        f.write("---\n\n")

        for i, job in enumerate(jobs, 1):
            f.write(f"## {i}. {job.get('title')} — {job.get('company')}\n")
            f.write(f"- **Location/Source:** {job.get('location', 'N/A')} ({job.get('source', 'N/A')})\n")
            f.write(f"- **Apply:** [{job.get('url', '#')}]({job.get('url', '#')})\n")
            f.write(f"- **AI Match Reason:** {job.get('eval_reason', 'N/A')}\n\n")

    print(f"[Notifier] Saved report → {filename}")
    return filename

def build_html_email(jobs, date_str):
    """Build a clean, professional HTML email body."""
    cards = ""
    for i, job in enumerate(jobs, 1):
        title   = job.get('title', 'N/A')
        company = job.get('company', 'N/A')
        loc     = job.get('location', 'N/A')
        source  = job.get('source', 'N/A')
        url     = job.get('url', '#')
        reason  = job.get('eval_reason', 'N/A')

        cards += f"""
        <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;
                    padding:20px 24px;margin-bottom:16px;">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
            <span style="background:#1a56db;color:white;border-radius:50%;
                         width:28px;height:28px;display:inline-flex;align-items:center;
                         justify-content:center;font-size:13px;font-weight:700;">{i}</span>
            <h3 style="margin:0;font-size:16px;color:#1e293b;">{title}</h3>
          </div>
          <p style="margin:0 0 4px;font-size:14px;color:#64748b;">
            🏢 <strong>{company}</strong> &nbsp;|&nbsp; 📍 {loc}
          </p>
          <p style="margin:0 0 10px;font-size:12px;color:#94a3b8;">Source: {source}</p>
          <p style="margin:0 0 12px;font-size:14px;color:#334155;
                    background:#f1f5f9;padding:10px 14px;border-radius:6px;
                    border-left:3px solid #1a56db;">
            🤖 <em>{reason}</em>
          </p>
          <a href="{url}" style="display:inline-block;background:#1a56db;color:white;
                                  text-decoration:none;padding:8px 18px;border-radius:6px;
                                  font-size:13px;font-weight:600;">Apply / View Job →</a>
        </div>"""

    no_match_msg = ""
    if not jobs:
        no_match_msg = """
        <div style="text-align:center;padding:40px;color:#64748b;">
          <p style="font-size:48px;margin:0">😔</p>
          <p>No jobs matched your strict criteria today.</p>
          <p style="font-size:13px;">Keep going — the right opportunity is coming!</p>
        </div>"""

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f8fafc;font-family:'Segoe UI',Arial,sans-serif;">
  <div style="max-width:640px;margin:0 auto;padding:24px 16px;">

    <!-- Header -->
    <div style="background:linear-gradient(135deg,#1a56db 0%,#7c3aed 100%);
                border-radius:12px;padding:28px 32px;margin-bottom:20px;color:white;">
      <h1 style="margin:0 0 4px;font-size:24px;">🎯 QlikHunter Daily Report</h1>
      <p style="margin:0;opacity:0.85;font-size:14px;">{date_str} &nbsp;•&nbsp; Hunting for Pradeep Thallapelly</p>
    </div>

    <!-- Summary badge -->
    <div style="text-align:center;margin-bottom:20px;">
      <span style="background:{'#dcfce7' if jobs else '#fee2e2'};
                   color:{'#166534' if jobs else '#991b1b'};
                   padding:10px 22px;border-radius:999px;font-size:15px;font-weight:700;">
        {'✅ ' + str(len(jobs)) + ' Job' + ('s' if len(jobs)!=1 else '') + ' Found Today!' if jobs else '😔 No Matches Today'}
      </span>
    </div>

    <!-- Job cards or no-match message -->
    {cards or no_match_msg}

    <!-- Criteria reminder -->
    <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:10px;
                padding:16px 20px;margin-top:24px;font-size:13px;color:#1e40af;">
      <strong>🎯 Your hunt criteria:</strong><br>
      Remote / Work From Anywhere (USD/GBP/EUR pay) &nbsp;<strong>OR</strong>&nbsp; Visa Sponsorship for relocation<br>
      <strong>Skills:</strong> Qlik Sense · QlikView · Power BI · dbt · Databricks · SQL · Analytics Engineering
    </div>

    <!-- Footer -->
    <p style="text-align:center;font-size:12px;color:#94a3b8;margin-top:20px;">
      Powered by QlikHunter 🤖 &nbsp;|&nbsp; Searches: LinkedIn · Remotive · Upwork<br>
      Next scan: tomorrow at 8:00 AM IST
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
    subject  = (f"🎯 QlikHunter: {len(jobs)} Match{'es' if len(jobs)!=1 else ''} Found — {date_str}"
                if jobs else f"😔 QlikHunter: No Matches Today — {date_str}")

    html_body = build_html_email(jobs, date_str)

    # Plain text fallback
    plain = f"QlikHunter Report {date_str}\n\nFound {len(jobs)} matching jobs today.\n\n"
    for i, job in enumerate(jobs, 1):
        plain += f"{i}. {job.get('title')} @ {job.get('company')}\n"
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
            text=f"😔 *QlikHunter* ({date_str}): No matching jobs today.",
            parse_mode="Markdown")
        return

    intro = f"🎯 *QlikHunter Report* — {date_str}\n✅ *{len(jobs)} job(s) found!*\n"
    await bot.send_message(chat_id=chat_id, text=intro, parse_mode="Markdown")

    for job in jobs[:10]:
        text  = f"*{job.get('title')}* @ {job.get('company')}\n"
        text += f"_{job.get('source')}_\n\n"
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
    save_local_markdown(jobs)
    send_email(jobs)
    send_telegram(jobs)
