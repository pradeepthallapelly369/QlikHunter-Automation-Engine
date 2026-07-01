import os
import smtplib
from email.message import EmailMessage
from datetime import datetime
import asyncio
from telegram import Bot

def save_local_markdown(jobs):
    """
    Saves the list of matched jobs to a beautiful Markdown file locally.
    """
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"qlick_jobs_{date_str}.md"
    
    with open(filename, 'w') as f:
        f.write(f"# Qlik Hunter Report ({date_str})\n\n")
        f.write(f"Found **{len(jobs)}** highly matching jobs today based on your criteria!\n\n")
        
        for job in jobs:
            f.write(f"### {job.get('title')} at {job.get('company')}\n")
            f.write(f"- **Location/Source:** {job.get('location')} ({job.get('source')})\n")
            f.write(f"- **Link:** [Apply/View Job]({job.get('url')})\n")
            f.write(f"- **AI Reasoning:** {job.get('eval_reason')}\n\n")
            
    print(f"[Notifier] Saved report to local file: {filename}")
    return filename

def send_email(jobs):
    """
    Sends an email using standard SMTP.
    Requires SMTP_EMAIL, SMTP_APP_PASSWORD, TARGET_EMAIL in environment.
    """
    sender_email = os.environ.get("SMTP_EMAIL")
    sender_pass = os.environ.get("SMTP_APP_PASSWORD")
    target_email = os.environ.get("TARGET_EMAIL")
    
    if not all([sender_email, sender_pass, target_email]):
        print("[Notifier] Missing email configuration in environment variables. Skipping email.")
        return
        
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    msg = EmailMessage()
    msg['Subject'] = f"Qlik Hunter: {len(jobs)} New Matches ({date_str})"
    msg['From'] = sender_email
    msg['To'] = target_email
    
    content = f"Found {len(jobs)} highly matching jobs today!\n\n"
    for job in jobs:
        content += f"({job.get('source')}) {job.get('title')} @ {job.get('company')}\n"
        content += f"Apply: {job.get('url')}\n"
        content += f"AI Note: {job.get('eval_reason')}\n"
        content += "\n---\n\n"
        
    msg.set_content(content)
    
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(sender_email, sender_pass)
            smtp.send_message(msg)
        print("[Notifier] Successfully sent email report.")
    except Exception as e:
        print(f"[Notifier Error] Failed to send email: {e}")

async def send_telegram_async(jobs):
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    
    if not all([bot_token, chat_id]):
        print("[Notifier] Missing telegram configuration. Skipping Telegram.")
        return
        
    bot = Bot(token=bot_token)
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    if not jobs:
        try:
            await bot.send_message(chat_id=chat_id, text=f"Qlik Hunter ({date_str}): No new matches today.")
        except Exception as e:
            print(f"Telegram error: {e}")
        return

    intro = f"🎯 *Qlik Hunter Report* ({date_str})\nFound {len(jobs)} matched jobs!\n"
    await bot.send_message(chat_id=chat_id, text=intro, parse_mode="Markdown")
    
    # Send individually or batched to avoid limits
    for job in jobs[:10]: # hard limit just in case
        text = f"*{job.get('title')}* at {job.get('company')}\n"
        text += f"_{job.get('source')}_\n\n"
        text += f"🧠 *Why it's a match:*\n{job.get('eval_reason')}\n\n"
        text += f"🔗 [Apply Here]({job.get('url')})"
        
        try:
            await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown", disable_web_page_preview=True)
        except Exception as e:
            print(f"[Notifier Error] Failed to send telegram message for a job: {e}")

def send_telegram(jobs):
    """ Wrapper for async telegram """
    asyncio.run(send_telegram_async(jobs))

def notify_all(jobs):
    """ Dispatch all chosen notifications. """
    save_local_markdown(jobs)
    send_email(jobs)
    send_telegram(jobs)
