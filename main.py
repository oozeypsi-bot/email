import csv
import os
import smtplib
import time
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import make_msgid

# Configuration from GitHub Actions Secrets (strip accidental spaces/newlines)
SENDER = os.environ["SENDER_EMAIL"].strip()
PASSWORD = os.environ["SENDER_APP_PASSWORD"].replace(" ", "").strip()
RECEIVER = os.environ["RECEIVER_EMAIL"].strip()

PLATFORM = "GITHUB-ACTIONS"
RUN_ID = datetime.now(timezone.utc).strftime("GHA_%Y%m%d_%H%M%S")
TARGET_SECONDS = [45, 50, 55, 60, 65]  # 5-email burst, 5s apart


def get_epoch_ms():
    return int(time.time() * 1000)


def connect_smtp():
    """Connect to Gmail SMTP over port 587 (STARTTLS) with debug output and retry."""
    for attempt in range(1, 4):
        try:
            server = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
            server.set_debuglevel(1)  # Prints exact SMTP server replies for diagnostics
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SENDER, PASSWORD)
            server.set_debuglevel(0)  # Turn off verbose output once logged in
            print(f"SMTP connected and logged in on attempt {attempt}")
            return server
        except smtplib.SMTPException as e:
            print(f"SMTP login attempt {attempt} failed: {e}")
            if attempt == 3:
                raise
            time.sleep(2)


def main():
    os.makedirs("logs", exist_ok=True)
    log_path = f"logs/send_log_{RUN_ID}.csv"

    # Pre-open SMTP connection to avoid handshake delay during the burst
    server = connect_smtp()

    # Align burst start to the next :45 second mark (UTC)
    now = datetime.now(timezone.utc)
    base_minute = now.replace(second=0, microsecond=0).timestamp()
    if now.second >= 40:
        base_minute += 60

    rows = []
    for idx, sec_offset in enumerate(TARGET_SECONDS, start=1):
        target_epoch = base_minute + sec_offset
        while time.time() < target_epoch:
            time.sleep(0.002)

        send_start_ms = get_epoch_ms()
        send_start_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        label = f"[{PLATFORM}] Run {RUN_ID} - Test {idx} (Target :{sec_offset}s)"
        msg_id = make_msgid(domain="gha.calibrate")

        msg = EmailMessage()
        msg["Subject"] = label
        msg["From"] = SENDER
        msg["To"] = RECEIVER
        msg["Message-ID"] = msg_id
        msg["X-Benchmark-Platform"] = PLATFORM
        msg.set_content(
            f"Platform: {PLATFORM}\n"
            f"Run ID: {RUN_ID}\n"
            f"Test: {idx}\n"
            f"Target Second: {sec_offset}\n"
            f"Send Start UTC (ISO): {send_start_iso}\n"
            f"Send Start UTC (ms): {send_start_ms}\n"
            f"Message-ID: {msg_id}\n"
        )

        server.send_message(msg)
        send_done_ms = get_epoch_ms()
        smtp_push_ms = send_done_ms - send_start_ms

        rows.append([
            RUN_ID,
            label,
            msg_id,
            sec_offset,
            0.000,  # Cloud runner is typically NTP-synced; no local PC skew
            send_start_iso,
            send_start_ms,
            send_done_ms,
            smtp_push_ms,
        ])
        print(f"Sent {label} | ID={msg_id} | Push={smtp_push_ms}ms")

    server.quit()

    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Run_ID",
            "Label",
            "Message_ID",
            "Planned_NTP_Second",
            "PC_Offset_Applied_S",
            "Send_Start_Local_MS",
            "Send_Start_NTP_Epoch_MS",
            "Send_Done_NTP_Epoch_MS",
            "SMTP_Push_MS",
        ])
        writer.writerows(rows)

    print(f"Saved log to {log_path}")


if __name__ == "__main__":
    main()