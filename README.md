# Modbus to CSV Logger

A lightweight, no-frills command-line Modbus TCP logger. Prompts for connection details, polls coils and holding registers on an interval, and streams every cycle to timestamped CSV files with hourly rotation. Pure Python with one external dependency — perfect for headless boxes, SSH sessions, and scripted runs.

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Protocol](https://img.shields.io/badge/protocol-Modbus%20TCP-green)
![Interface](https://img.shields.io/badge/interface-CLI-lightgrey)
![Status](https://img.shields.io/badge/status-active-brightgreen)

---

## Overview

This is the headless sibling of a GUI logger — same job, no Tkinter, no Matplotlib, no display required. Run it on a Raspberry Pi, a jump host, a screen/tmux session, or schedule it under cron/systemd. It will:

1. Prompt at startup for PLC IP, port, and polling interval (or accept defaults).
2. Connect to the target Modbus TCP server and confirm the link.
3. Poll a fixed window of coils and holding registers each cycle.
4. Print every reading to stdout for live visibility.
5. Append every cycle to a CSV file in `modbus_logs/`, rotating hourly.
6. Exit cleanly on `Ctrl+C` and close the Modbus connection.

It pairs with the [Simple HVAC Simulator](#) for self-contained lab work, or with any real Modbus TCP device you have authorization to read.

---

## When to Use This vs. the GUI Version

| Use case | Pick this CLI tool | Pick the GUI version |
|----------|-------------------|---------------------|
| Headless server, SSH, container | ✅ | ❌ |
| Long-running unattended capture | ✅ | ➖ |
| Cron / systemd scheduled runs | ✅ | ❌ |
| Live visual analysis during a demo | ❌ | ✅ |
| Interactive parameter changes mid-session | ❌ | ✅ |
| Lowest possible dependency footprint | ✅ | ❌ |

Both write the same CSV format, so you can capture with this tool and analyze with whatever you prefer afterward.

---

## Features

- **Interactive prompts at startup** — IP, port, and polling interval, each with sensible defaults
- **CSV logging with hourly rotation** — one tidy file per hour, ISO 8601 timestamps, headers included
- **Excel-friendly** — gracefully retries writes if the CSV is open in another program rather than crashing
- **Live console output** — every poll cycle prints to stdout so you can tail or `grep` it in real time
- **Graceful shutdown** — `Ctrl+C` closes the Modbus client cleanly
- **Single-file, single-dependency** — drop it on a box, install pymodbus, run

---

## Prerequisites

- Python 3.8 or newer
- `pymodbus` (3.x branch — uses the modern `pymodbus.client.ModbusTcpClient` API)

Everything else (`csv`, `datetime`, `time`, `logging`, `os`) is standard library.

---

## Installation

```bash
# Clone the repo
git clone https://github.com/<your-username>/modbus2csv.git
cd modbus2csv

# (Optional) virtual environment
python -m venv venv
source venv/bin/activate          # Linux/macOS
venv\Scripts\activate             # Windows

# Install the one dependency
pip install pymodbus
```

---

## Usage

```bash
python modbus2csv.py
```

You'll be prompted for three things:

```
Enter PLC IP (default 127.0.0.1):
Enter port (default 502):
Enter polling interval in seconds (default 1):
```

Hit Enter on any of them to accept the default. Once connected, the script prints a confirmation line and starts streaming readings:

```
[*] Connecting to PLC at 127.0.0.1:502...
[+] Connected successfully!
[*] Polling every 1.0 second(s)

[*] Created new log file: modbus_logs/modbus_data_2026-04-29_14-30-12.csv
[2026-04-29T14:30:13.451217] Coils: [0, 0, 1, 0, 0, 0, 0, 0, 0, 0] | Registers: [0, 0, 0, 72, 0, 75, 0, 0, 0, 0]
[2026-04-29T14:30:14.456891] Coils: [0, 0, 1, 0, 0, 0, 0, 0, 0, 0] | Registers: [0, 0, 0, 72, 0, 74, 0, 0, 0, 0]
...
```

Press `Ctrl+C` to stop. The script will close the Modbus connection cleanly and exit.

> **Note:** Polling starts at Modbus address `0`. If your target uses 1-based addressing in its docs, the first coil/register the tool reads is what your docs call coil/register #1.

---

## Configuration

A few values are hardcoded near the top of the script — edit them directly for your environment:

```python
START_ADDR = 0      # Starting address (0 or 1 depending on your device)
NUM_COILS = 10      # Number of coils to poll
NUM_REGS  = 10      # Number of holding registers to poll
LOG_DIR   = "modbus_logs"   # Where CSV files land
```

There's also a debug logging block commented out at the top:

```python
# logging.basicConfig()
# logging.getLogger().setLevel(logging.DEBUG)
```

Uncomment both lines if you need to troubleshoot the underlying Modbus traffic — pymodbus will spill detailed protocol-level info to stderr.

---

## CSV Output Format

Files land in `modbus_logs/modbus_data_YYYY-MM-DD_HH-MM-SS.csv` with this header layout:

```
timestamp, coil_1, coil_2, ..., coil_N, reg_1, reg_2, ..., reg_N
```

- `timestamp` — ISO 8601 string with microseconds, generated per poll cycle
- `coil_X` — `0` or `1`
- `reg_X` — 16-bit unsigned integer (0–65535) as returned by the device

A new file is created automatically every hour. Each invocation also creates a fresh file at startup — there's no append-to-existing-file behavior, which keeps each session cleanly separated.

---

## Running Unattended

The CLI nature makes it easy to run as a long-lived background job. A few patterns:

**tmux / screen**
```bash
tmux new -s modbus
python modbus2csv.py
# Detach with Ctrl-B then D; reattach with: tmux attach -t modbus
```

**Background with logging**
```bash
nohup python modbus2csv.py < <(echo -e "10.0.0.50\n502\n5") > modbus_console.log 2>&1 &
```

The `<(echo ...)` trick feeds the three prompt answers (IP, port, interval) into stdin so the script can run fully unattended.

**systemd unit**

A minimal unit file looks like this:

```ini
[Unit]
Description=Modbus to CSV Logger
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/modbus2csv
ExecStart=/bin/bash -c 'echo -e "10.0.0.50\n502\n5" | /opt/modbus2csv/venv/bin/python modbus2csv.py'
Restart=on-failure
User=modbus

[Install]
WantedBy=multi-user.target
```

For long-term unattended use, consider refactoring the prompts into command-line arguments — see Contributing below.

---

## Lab Use Cases

**Long-duration baselining**
- Run for 24+ hours to capture a full day's worth of normal device behavior
- Use the resulting CSVs as a known-good reference for anomaly detection or detection rule tuning

**Pentest evidence collection**
- Start the logger before an exercise, stop after — you've got timestamped CSV evidence of every register and coil state
- Hourly rotation gives natural per-hour evidence chunks for reporting

**Field troubleshooting**
- SSH into a jump box, point at a flaky device, walk away
- Review CSVs in Excel/pandas to spot intermittent issues

**Detection engineering datasets**
- Capture clean traffic for one session, captured-while-attacked traffic for another
- Use the resulting paired CSVs as labeled training data for ML detectors or sigma rules

---

## Known Limitations

- **Holding registers only** — input registers (FC 4) and discrete inputs (FC 2) aren't read. Extend the polling loop if your target uses those.
- **Hardcoded counts and start address** — `NUM_COILS`, `NUM_REGS`, and `START_ADDR` are constants in the script, not prompts. Edit them in the source.
- **Unsigned 16-bit only** — registers are stored as raw unsigned integers. Signed values, 32-bit floats, or strings will need post-processing.
- **No reconnect logic** — if the link drops mid-session, the script will fail subsequent reads but won't try to reconnect. Wrap with `Restart=on-failure` in systemd or a shell loop if you need durability.
- **No authentication** — Modbus TCP doesn't have any. If your target sits behind a gateway that requires it, you'll need to add it to the client setup.

---

## Contributing

Issues and PRs welcome. A short list of high-value additions:

- Replace interactive prompts with `argparse` flags so it runs cleanly under cron/systemd
- Configurable starting address, function code, and per-call register counts
- Signed integer, 32-bit float, and string register decoding
- Automatic reconnection with exponential backoff
- Optional JSON-lines output alongside CSV for easier downstream parsing

---

## Disclaimer

This is a generic Modbus TCP client. Modbus has no built-in authentication or authorization, and aggressive polling can affect device performance on real production systems. Only point this tool at devices you own or have explicit written authorization to read.

You are solely responsible for how you use this code.

---

## License

Add a license file (MIT, Apache 2.0, or similar) to declare reuse terms. Until then, all rights reserved by default.

---

## Author

Built as a hands-on companion tool for OT/ICS cybersecurity training and Modbus lab work.
