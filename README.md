# Automated Customer Support Analyzer

An ETL pipeline that reads customer support tickets from a CSV file, enriches each ticket with AI-powered insights using **Azure AI Language**, and saves the results to CSV and Excel.

---

## What It Does

| Stage | Description |
|-------|-------------|
| **Extract** | Loads `tickets.csv` containing raw customer email text |
| **Transform** | Calls Azure AI Language to extract Sentiment, Key Phrases, and Named Entities per ticket (in batches of 10) |
| **Load** | Saves enriched output to `enriched_tickets.csv` and `enriched_tickets.xlsx` |

---

## Project Structure

```
Automated Customer Support Analyzer/
│
├── main.py                  # ETL pipeline (entry point)
├── tickets.csv              # Input — raw support tickets (not committed)
├── enriched_tickets.csv     # Output — AI-enriched results (not committed)
├── enriched_tickets.xlsx    # Output — Excel version (not committed)
│
├── .env                     # Azure credentials (not committed — see below)
├── .env.example             # Template for credentials
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Prerequisites

- Python 3.10+
- An [Azure AI Language](https://azure.microsoft.com/en-us/products/ai-services/ai-language) resource (free tier works)

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/customer-support-analyzer.git
cd customer-support-analyzer
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Azure credentials

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

Open `.env` and set:

```env
AZURE_ENDPOINT=https://<your-resource-name>.cognitiveservices.azure.com/
AZURE_KEY=<your-32-character-key>
```

> **Where to find these:** Azure Portal → your Language resource → **Keys and Endpoint** in the left sidebar.

### 5. Prepare your input file

Create `tickets.csv` in the project root with at minimum these two columns:

```csv
ticket_id,customer_email
1,"My order hasn't arrived and it's been 2 weeks. Very frustrated."
2,"Great service! The replacement part arrived the next day."
3,"I can't log into my account on the Microsoft website."
```

---

## Running the Pipeline

```bash
python main.py
```

Expected console output:

```
[INFO] Loaded 3 row(s) from 'tickets.csv'.
  [BATCH 1] Processing final 3 row(s).
[LOAD] Saved 'enriched_tickets.csv' and 'enriched_tickets.xlsx'.
```

---

## Output Columns

The enriched output contains all original columns plus:

| Column | Description | Example |
|--------|-------------|---------|
| `sentiment` | Overall tone of the ticket | `negative`, `positive`, `neutral`, `mixed` |
| `key_phrases` | Most important phrases in the text | `order, 2 weeks, frustrated` |
| `entities` | Named products, orgs, and locations | `Microsoft (Organization)` |

Rows with empty or missing text are skipped and marked `N/A`. Rows where the API call fails are marked `Error`.

---

## Error Reference

| Message | Cause | Fix |
|---------|-------|-----|
| `AZURE_KEY or AZURE_ENDPOINT missing` | `.env` file missing or incomplete | Copy `.env.example` to `.env` and fill in credentials |
| `Network error — cannot reach Azure endpoint` | DNS resolution failed | Run `nslookup <your-endpoint-host>` to verify the hostname; check the Azure Portal to confirm the resource exists |
| `HTTP 401` | Invalid API key | Copy Key 1 again from **Keys and Endpoint** in the Azure Portal |
| `HTTP 429` | Rate limit exceeded | Reduce batch frequency or upgrade to a paid Azure tier |
| `tickets.csv not found` | Input file missing | Create `tickets.csv` in the project root |

---

## Dependencies

```
pandas==2.2.*
azure-ai-textanalytics==5.4.0
python-dotenv
openpyxl
```

Install all at once:

```bash
pip install -r requirements.txt
```

---

## Security Notes

- `.env` is listed in `.gitignore` and will **never** be committed
- Input and output CSV/XLSX files are also excluded (they may contain customer PII)
- Use `.env.example` as a safe template to share credential structure with teammates

---

## .env.example

```env
AZURE_ENDPOINT=https://<your-resource-name>.cognitiveservices.azure.com/
AZURE_KEY=<your-key-here>
```

---

## License

MIT# Automated_Customer_Support_Analyzer_Azure_AI
# Automated_Customer_Support_Analyzer_Azure_AI
# Automated_Customer_Support_Analyzer_Azure_AI
