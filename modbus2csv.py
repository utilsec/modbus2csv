from pymodbus.client import ModbusTcpClient
import csv
import datetime
import time
import logging
import os

# Optional: enable debug logging for troubleshooting
# logging.basicConfig()
# logging.getLogger().setLevel(logging.DEBUG)

# ----------------------------
# User input
# ----------------------------
PLC_IP = input("Enter PLC IP (default 127.0.0.1): ") or "127.0.0.1"
PLC_PORT = input("Enter port (default 502): ")
PLC_PORT = int(PLC_PORT) if PLC_PORT.strip() else 502
START_ADDR = 0   # Try 1 if your PLC starts addressing at 1
NUM_COILS = 10   # Adjust as needed
NUM_REGS = 10    # Adjust as needed

# Ask user for polling period
try:
    POLL_INTERVAL = float(input("Enter polling interval in seconds (default 1): ") or 1)
except ValueError:
    print("[!] Invalid input. Using default 1 second.")
    POLL_INTERVAL = 1

# ----------------------------
# Log directory setup
# ----------------------------
LOG_DIR = "modbus_logs"
os.makedirs(LOG_DIR, exist_ok=True)

# ----------------------------
# Helper: Create timestamped CSV file
# ----------------------------
def create_new_csv():
    timestamp_str = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(LOG_DIR, f"modbus_data_{timestamp_str}.csv")

    fieldnames = ["timestamp"]
    fieldnames += [f"coil_{i+1}" for i in range(NUM_COILS)]
    fieldnames += [f"reg_{i+1}" for i in range(NUM_REGS)]

    with open(filename, "w", newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

    print(f"[*] Created new log file: {filename}")
    return filename, fieldnames

# ----------------------------
# Connect to Modbus PLC
# ----------------------------
print(f"\n[*] Connecting to PLC at {PLC_IP}:{PLC_PORT}...")
client = ModbusTcpClient(PLC_IP, port=PLC_PORT)

if not client.connect():
    print(f"[!] Could not connect to {PLC_IP}:{PLC_PORT}")
    exit(1)

print(f"[+] Connected successfully!")
print(f"[*] Polling every {POLL_INTERVAL} second(s)\n")

# ----------------------------
# Start with a new CSV file
# ----------------------------
CSV_FILE, fieldnames = create_new_csv()
log_start_time = time.time()

# ----------------------------
# Poll loop with hourly rotation & safe writing
# ----------------------------
try:
    while True:
        # Check if an hour has passed -> rotate log
        elapsed = time.time() - log_start_time
        if elapsed >= 3600:  # Rotate every hour
            CSV_FILE, fieldnames = create_new_csv()
            log_start_time = time.time()

        row = {"timestamp": datetime.datetime.now().isoformat()}

        # Read coils
        coils = client.read_coils(START_ADDR, NUM_COILS)
        if hasattr(coils, "bits"):
            coil_values = [int(bit) for bit in coils.bits[:NUM_COILS]]
            for i, bit in enumerate(coil_values):
                row[f"coil_{i+1}"] = bit
        else:
            print("[!] Coil read error:", coils)
            coil_values = []

        # Read holding registers
        regs = client.read_holding_registers(START_ADDR, NUM_REGS)
        if hasattr(regs, "registers"):
            reg_values = regs.registers[:NUM_REGS]
            for i, val in enumerate(reg_values):
                row[f"reg_{i+1}"] = val
        else:
            print("[!] Register read error:", regs)
            reg_values = []

        # Print values to screen
        print(f"[{row['timestamp']}] Coils: {coil_values} | Registers: {reg_values}")

        # Append to CSV safely (handle file lock errors)
        success = False
        while not success:
            try:
                with open(CSV_FILE, "a", newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writerow(row)
                success = True
            except PermissionError:
                print("[!] CSV file is currently open or locked. Retrying in 2 seconds...")
                time.sleep(2)

        time.sleep(POLL_INTERVAL)

except KeyboardInterrupt:
    print("\n[!] Stopped by user.")

finally:
    client.close()
    print("[*] Connection closed.")
