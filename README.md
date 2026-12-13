# BrowserTrace
### A Cross-Artifact Forensic Analysis Framework for Mozilla Firefox Browser Data

## 1. Overview

BrowserTrace is a Python-based digital forensics tool designed to acquire and analyse selected Mozilla Firefox browser artifacts.

It extracts browsing history, cookie metadata and favicon associations from Firefox SQLite databases. It also performs cross-artifact correlation to identify overlapping domain information across browsing history and cookie records.

The framework generates structured JSON reports to support browser forensic examination.

## System Architecture

<img width="1268" height="1804" alt="image" src="https://github.com/user-attachments/assets/afdc0ea9-e99f-43a4-b3dc-d071ca2b69b2" />

## 2. Features

- **Evidence Acquisition:** Copies selected Firefox SQLite databases and available sidecar files.
- **Integrity Verification:** Calculates SHA-256 hashes before and after acquisition to verify file integrity.
- **History Analysis:** Extracts browsing history, timestamps, visit types and recorded navigation relationships.
- **Cookie Analysis:** Extracts cookie metadata, including host, name, expiry and security attributes. Cookie values are excluded.
- **Favicon Analysis:** Extracts relationships between visited page URLs and stored favicon records.
- **Cross-Artifact Correlation:** Compares history domains with cookie domains.
- **JSON Reporting:** Generates structured reports for further examination.

## 3. Project Structure

```text
BrowserTrace/
│
├── browsertrace/
│   ├── acquisition.py
│   ├── history_parser.py
│   ├── cookie_parser.py
│   ├── favicon_parser.py
│   └── correlation.py
│
├── evidence/       # Local forensic evidence, not included in Git
├── profiles/       # Local Firefox test profiles, not included in Git
├── reports/        # Generated JSON analysis reports
├── case_study/
├── main.py
├── README.md
└── .gitignore
```

## 4. Requirements

- Python 3
- Mozilla Firefox profile
- SQLite databases from the Firefox profile

Python dependencies used are part of the standard library:
- sqlite3
- hashlib
- argparse
- json
- shutil
- pathlib
- datetime
- urllib.parse
- collections

No external Python packages are currently required.

## 5. Usage

Run commands from the project root directory.

### 5.1 Evidence Acquisition

```bash
python3 browsertrace/acquisition.py \
--source "/path/to/firefox/profile" \
--destination "evidence/case1"
```

This copies the selected Firefox databases and available sidecar files and generates a SHA-256 acquisition manifest.

### 5.2 History Analysis

```bash
python3 browsertrace/history_parser.py \
--database evidence/case1/places.sqlite \
--output reports/history.json
```

### 5.3 Cookie Analysis

```bash
python3 browsertrace/cookie_parser.py \
--database evidence/case1/cookies.sqlite \
--output reports/cookies.json
```

### 5.4 Favicon Analysis

```bash
python3 browsertrace/favicon_parser.py \
--database evidence/case1/favicons.sqlite \
--output reports/favicons.json
```

### 5.5 Cross-Artifact Correlation

```bash
python3 browsertrace/correlation.py \
--history reports/history.json \
--cookies reports/cookies.json \
--output reports/correlation.json
```

## 6. Experimental Evaluation

BrowserTrace was evaluated using controlled Firefox browsing experiments.

The experiments examined:

1. Baseline browsing activity.
2. Changes in browser artifacts following selective history deletion.
3. Cross-artifact relationships after visiting multiple websites.

The analysis demonstrated that different browser artifacts can exhibit different changes following a deletion operation. History, cookies and favicon associations therefore need to be examined independently and in combination.

## 7. Limitations

- Currently supports Mozilla Firefox browser artifacts.
- Does not recover deleted records from SQLite unallocated pages.
- Does not perform RAM or volatile-memory analysis.
- Does not analyse network traffic.
- Does not extract saved passwords or cookie values.
- Domain correlation does not independently prove direct user navigation.
- SHA-256 matching verifies acquired-file integrity relative to the source at acquisition time. It does not establish the authenticity of the original evidence before acquisition.

## 8. Future Scope

Potential improvements include:

- Deleted-record recovery.
- Support for additional browsers.
- Graphical user interface.
- Timeline visualisation.
- Additional forensic artifact correlation.

## 9. Disclaimer

BrowserTrace is an academic digital forensics project intended for controlled research and educational purposes. It should be used only on browser data that the examiner is authorised to access.

