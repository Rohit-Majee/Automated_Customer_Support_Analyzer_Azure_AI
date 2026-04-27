import os
import sys
import pandas as pd
from dotenv import load_dotenv
from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError, ServiceRequestError
# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
INPUT_FILE  = "tickets.csv"
OUTPUT_CSV  = "enriched_tickets.csv"
OUTPUT_XLSX = "enriched_tickets.xlsx"
COLUMN_TEXT = "customer_email"
BATCH_SIZE  =10           # Azure free-tier hard limit
SENTINEL    = "N/A"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_valid_text(value) -> bool:
    """Return True only for non-empty, non-whitespace strings."""
    return isinstance(value, str) and bool(value.strip())


def process_batch(client, texts, indices, sentiments, key_phrases_list, entities_list):
    """
    Send one batch to all three Azure endpoints.
    If a network error occurs on any call, remaining calls are skipped
    immediately since the host is clearly unreachable.
    """

    # ---- 1. Sentiment -------------------------------------------------- #
    try:
        results = client.analyze_sentiment(texts)
        for i, doc in zip(indices, results):
            sentiments[i] = doc.sentiment if not doc.is_error else "Error"
    except HttpResponseError as e:
        print(f"[ERROR] Sentiment batch failed (HTTP {e.status_code}): {e.message}")
        for i in indices:
            sentiments[i] = "Error"
    except ServiceRequestError as e:
        print(f"[ERROR] Network error on Sentiment — cannot reach Azure endpoint.\nDetail: {e}")
        for i in indices:
            sentiments[i] = "Error"
            key_phrases_list[i] = "Error"   # mark remaining columns too
            entities_list[i] = "Error"
        return  # ← exit early, no point hitting the same dead host twice more

    # ---- 2. Key Phrases ------------------------------------------------ #
    try:
        results = client.extract_key_phrases(texts)
        for i, doc in zip(indices, results):
            key_phrases_list[i] = ", ".join(doc.key_phrases) if not doc.is_error else "Error"
    except HttpResponseError as e:
        print(f"[ERROR] Key Phrases batch failed (HTTP {e.status_code}): {e.message}")
        for i in indices:
            key_phrases_list[i] = "Error"
    except ServiceRequestError as e:
        print(f"[ERROR] Network error on Key Phrases — cannot reach Azure endpoint.\nDetail: {e}")
        for i in indices:
            key_phrases_list[i] = "Error"
            entities_list[i] = "Error"      # mark NER too
        return  # ← exit early

    # ---- 3. Named Entity Recognition ----------------------------------- #
    try:
        results = client.recognize_entities(texts)
        for i, doc in zip(indices, results):
            if doc.is_error:
                entities_list[i] = "Error"
            else:
                entities_list[i] = ", ".join(e.text for e in doc.entities) or SENTINEL
    except HttpResponseError as e:
        print(f"[ERROR] NER batch failed (HTTP {e.status_code}): {e.message}")
        for i in indices:
            entities_list[i] = "Error"
    except ServiceRequestError as e:
        print(f"[ERROR] Network error on NER — cannot reach Azure endpoint.\nDetail: {e}")
        for i in indices:
            entities_list[i] = "Error"


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run():
    load_dotenv()
    key      = os.getenv("AZURE_KEY", "").strip()
    endpoint = os.getenv("AZURE_ENDPOINT", "").strip()

    # 1. Credential check — fail fast with a clear message
    if not key or not endpoint:
        print("[ERROR] AZURE_KEY or AZURE_ENDPOINT missing from .env")
        sys.exit(1)

    client = TextAnalyticsClient(endpoint=endpoint, credential=AzureKeyCredential(key))

    # 2. Load CSV — guard against missing file and missing column
    try:
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print(f"[ERROR] '{INPUT_FILE}' not found.")
        sys.exit(1)

    if COLUMN_TEXT not in df.columns:
        print(f"[ERROR] Column '{COLUMN_TEXT}' not found. Available: {list(df.columns)}")
        sys.exit(1)

    n = len(df)
    print(f"[INFO] Loaded {n} row(s) from '{INPUT_FILE}'.")

    # Pre-fill result lists with sentinel so skipped rows are explicit
    sentiments       = [SENTINEL] * n
    key_phrases_list = [SENTINEL] * n
    entities_list    = [SENTINEL] * n

    # 3. Batch processing — collect valid rows into chunks of BATCH_SIZE
    pending_texts   = []
    pending_indices = []
    batch_num       = 0

    for i, text in enumerate(df[COLUMN_TEXT]):
        if not is_valid_text(text):
            print(f"[WARNING] Row {i} skipped — empty or NaN text.")
            continue

        pending_texts.append(text.strip())
        pending_indices.append(i)

        if len(pending_texts) == BATCH_SIZE:
            batch_num += 1
            print(f"  [BATCH {batch_num}] Processing rows {pending_indices[0]}–{pending_indices[-1]}.")
            process_batch(client, pending_texts, pending_indices,
                          sentiments, key_phrases_list, entities_list)
            pending_texts.clear()
            pending_indices.clear()

    # Tail batch — rows that didn't fill a complete chunk
    if pending_texts:
        batch_num += 1
        print(f"  [BATCH {batch_num}] Processing final {len(pending_texts)} row(s).")
        process_batch(client, pending_texts, pending_indices,
                      sentiments, key_phrases_list, entities_list)

    # 4. Attach results and save
    df["sentiment"]   = sentiments
    df["key_phrases"] = key_phrases_list
    df["entities"]    = entities_list

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    try:
        df.to_excel(OUTPUT_XLSX, index=False)        # requires openpyxl
        print(f"[LOAD] Saved '{OUTPUT_CSV}' and '{OUTPUT_XLSX}'.")
    except ModuleNotFoundError:
        print(f"[WARNING] openpyxl not installed — skipped Excel output. "
              f"CSV saved as '{OUTPUT_CSV}'.")


if __name__ == "__main__":
    run()