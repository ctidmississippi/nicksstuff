#!/usr/bin/env python3
"""Email the day's Kindle edition to a Send to Kindle address.

usage: send_kindle.py EPUB_PATH TITLE
Reads SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS and KINDLE_TO from the
environment (GitHub secrets). The sending address (SMTP_USER) must be on the
Kindle account's Approved Personal Document Email List.
"""
import os, smtplib, ssl, sys
from email.message import EmailMessage
from pathlib import Path

path, title = Path(sys.argv[1]), sys.argv[2]
need = ["SMTP_HOST", "SMTP_USER", "SMTP_PASS", "KINDLE_TO"]
missing = [k for k in need if not os.environ.get(k)]
if missing:
    sys.exit(f"Not sending: missing {', '.join(missing)}")

msg = EmailMessage()
msg["From"] = os.environ["SMTP_USER"]
msg["To"] = os.environ["KINDLE_TO"]
msg["Subject"] = title
msg.set_content(f"{title}, for the Kindle.")
msg.add_attachment(path.read_bytes(), maintype="application", subtype="epub+zip", filename=path.name)

port = int(os.environ.get("SMTP_PORT") or 465)
ctx = ssl.create_default_context()
if port == 465:
    with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], port, context=ctx, timeout=60) as s:
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.send_message(msg)
else:
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=60) as s:
        s.starttls(context=ctx)
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.send_message(msg)
print(f"Sent {path.name}")
