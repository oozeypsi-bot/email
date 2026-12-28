import smtplib
import time
import os
from datetime import datetime, timezone
from email.message import EmailMessage

# --- CONFIG ---
SENDER_EMAIL = "sanya.bhatia990@gmail.com"
SENDER_APP_PASS = os.environ.get("SENDER_APP_PASS", "").replace(" ", "").strip()
RECEIVER_EMAIL = "trailmail871@gmail.com"
CC_EMAIL = ""  # Optional: "sonalbhalla101@gmail.com"

BURST_COUNT = 5
INTERVAL_SEC = 5


def run_burst():
    if not SENDER_APP_PASS:
        raise ValueError("SENDER_APP_PASS secret is missing!")

    run_tag = datetime.now(timezone.utc).strftime("%H%M%S")
    print(f"Starting GitHub Actions burst [RUN-{run_tag}]...")

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(SENDER_EMAIL, SENDER_APP_PASS)

        burst_start = time.time()
        for i in range(1, BURST_COUNT + 1):
            if i > 1:
                next_target = burst_start + ((i - 1) * INTERVAL_SEC)
                sleep_needed = next_target - time.time()
                if sleep_needed > 0:
                    time.sleep(sleep_needed)

            label = f"Test {i}"
            subject = f"[RUN-{run_tag}] {label} - Latency Probe"

            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = SENDER_EMAIL
            msg["To"] = RECEIVER_EMAIL
            if CC_EMAIL.strip():
                msg["Cc"] = CC_EMAIL.strip()

            sent_ms = time.time_ns() / 1_000_000
            sent_iso = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            msg.set_content(f"Sent at: {sent_iso} ({int(sent_ms)} ms)")

            t0 = time.perf_counter()
            server.send_message(msg)
            smtp_ms = round((time.perf_counter() - t0) * 1000, 1)

            print(f"SENT {label} at {sent_iso} (SMTP send: {smtp_ms} ms)")

    print("Burst complete!")


if __name__ == "__main__":
    run_burst()