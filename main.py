import smtplib
import time
import os
from datetime import datetime, timezone
from email.message import EmailMessage

# --- CONFIG ---
SENDER_EMAIL = "sanya.bhatia990@gmail.com"
SENDER_APP_PASS = os.environ.get("SENDER_APP_PASS", "").replace(" ", "").strip()
RECEIVER_EMAIL = "oozey.psi@gmail.com"
CC_EMAIL = "sonalbhalla101@gmail.com"

BURST_COUNT = 5          # Emails per burst
INTERVAL_SEC = 5         # Seconds between emails in a burst
TOTAL_BURSTS = 12        # 12 bursts * 5 mins = 60 mins (1 hour)
BURST_GAP_SEC = 300      # 5 minutes (300 seconds) between burst starts


def send_single_burst(burst_num):
    run_tag = datetime.now(timezone.utc).strftime("%H%M%S")
    print(f"\n--- Starting Burst {burst_num}/{TOTAL_BURSTS} [RUN-{run_tag}] ---")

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
            subject = f"[RUN-{run_tag}] B{burst_num} {label} - Latency Probe"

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

            print(f"SENT Burst {burst_num} {label} at {sent_iso} (SMTP send: {smtp_ms} ms)")

    print(f"--- Burst {burst_num}/{TOTAL_BURSTS} complete! ---")


def run_for_one_hour():
    if not SENDER_APP_PASS:
        raise ValueError("SENDER_APP_PASS secret is missing!")

    overall_start = time.time()
    print(f"Starting 1-hour GitHub Actions test: {TOTAL_BURSTS} bursts, {BURST_COUNT} emails each.")

    for burst_num in range(1, TOTAL_BURSTS + 1):
        try:
            send_single_burst(burst_num)
        except Exception as e:
            print(f"ERROR in Burst {burst_num}: {e}")

        if burst_num < TOTAL_BURSTS:
            next_burst_time = overall_start + (burst_num * BURST_GAP_SEC)
            sleep_sec = next_burst_time - time.time()
            if sleep_sec > 0:
                print(f"Waiting {round(sleep_sec, 1)}s until Burst {burst_num + 1}...")
                time.sleep(sleep_sec)

    print("\nAll 12 bursts finished! 1-hour latency probe complete.")


if __name__ == "__main__":
    run_for_one_hour()