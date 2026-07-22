"""
Knowledge Graph Demo — Customer 360 Data Generation

Synthetic dataset for a Stardog-compatible Customer 360 / retention-risk demo.
Hero Marcus Webb carries embedded churn, velocity, and employer-concentration
signals that the graph can surface across siloed source systems.

Usage:
    python kg_datagen_template.py
    python kg_datagen_template.py --date-now 2026-07-14
"""

import argparse
import json
import random
import re
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

random.seed(42)
fake = Faker()
Faker.seed(42)

# ============================================================================
# HERO ENTITY — hardcode every field; do NOT randomize
# ============================================================================
# Focal customer: long-tenured retail banking client whose spend velocity and
# satisfaction are declining while his employer’s layoff risk is elevated.

HERO_ENTITY = {
    "Entity_ID":     "C360_HERO_001",
    "Full_Name":     "Marcus Webb",
    "DOB":           "1980-06-15",
    "SSN":           "512-44-9901",
    "Credit_Score":  680,
    "Email":         "marcus.webb@example.com",
    "Phone":         "(312) 555-0199",
    "Address_Street":"742 Evergreen Terrace",
    "Address_City":  "Springfield",
    "Address_State": "IL",
    "Address_Zip":   "62701",
    "Employer":      "Apex Logistics Inc",
    "Entity_Since":  "2015-04-10",
    "Risk_Rating":   "Medium",
    "Role":          "Churn-risk hero with employer concentration exposure",
}

# Related entities — household + shared-device breadcrumbs for graph inference
HERO_RELATED = [
    {
        "Entity_ID":     "C360_REL_002",
        "Full_Name":     "Dana Webb",
        "DOB":           "1983-11-20",
        "SSN":           "512-44-7732",
        "Credit_Score":  705,
        "Email":         "dana.webb@example.com",
        "Phone":         "(312) 555-0244",
        "Address_Street":"742 Evergreen Terrace",
        "Address_City":  "Springfield",
        "Address_State": "IL",
        "Address_Zip":   "62701",
        "Employer":      "Meridian Health Group",
        "Entity_Since":  "2016-09-01",
        "Risk_Rating":   "Low",
        "Role":          "Household Member",
    },
    {
        "Entity_ID":     "C360_REL_003",
        "Full_Name":     "Jordan Webb",
        "DOB":           "2002-03-08",
        "SSN":           "512-55-1188",
        "Credit_Score":  640,
        "Email":         "jordan.webb@example.com",
        "Phone":         "(312) 555-0310",
        "Address_Street":"742 Evergreen Terrace",
        "Address_City":  "Springfield",
        "Address_State": "IL",
        "Address_Zip":   "62701",
        "Employer":      "Prairie State University",
        "Entity_Since":  "2021-08-15",
        "Risk_Rating":   "Low",
        "Role":          "Dependent / Shared Device User",
    },
]

HERO_CLUSTER_ID = "HH_HERO"

# Shared digital breadcrumbs for the hero household (device + IP)
HERO_DEVICE_ID = "a3f1c9e2-7b4d-4e8a-9c21-55d0ab12ef44"
HERO_PUBLIC_IP = "98.214.55.120"

# ============================================================================
# NAMED REFERENCE DATA
# ============================================================================

NAMED_EMPLOYERS = [
    {"Employer_ID": "EMP_001", "Name": "Apex Logistics Inc",        "Industry": "Transportation",  "SIC": "4731", "Layoff_Risk_Score": 78, "Target_Customers": 90},
    {"Employer_ID": "EMP_002", "Name": "Meridian Health Group",     "Industry": "Healthcare",      "SIC": "8062", "Layoff_Risk_Score": 15, "Target_Customers": 70},
    {"Employer_ID": "EMP_003", "Name": "Prairie State University",  "Industry": "Education",       "SIC": "8221", "Layoff_Risk_Score": 22, "Target_Customers": 55},
    {"Employer_ID": "EMP_004", "Name": "Northbridge Capital",       "Industry": "Financial",       "SIC": "6211", "Layoff_Risk_Score": 35, "Target_Customers": 40},
    {"Employer_ID": "EMP_005", "Name": "Heartland Manufacturing",   "Industry": "Manufacturing",   "SIC": "3499", "Layoff_Risk_Score": 71, "Target_Customers": 85},
    {"Employer_ID": "EMP_006", "Name": "BrightPath Retail Co",      "Industry": "Retail",          "SIC": "5311", "Layoff_Risk_Score": 48, "Target_Customers": 60},
    {"Employer_ID": "EMP_007", "Name": "Cedar Creek Energy",        "Industry": "Utilities",       "SIC": "4911", "Layoff_Risk_Score": 28, "Target_Customers": 35},
    {"Employer_ID": "EMP_008", "Name": "Summit Cloud Systems",      "Industry": "Technology",      "SIC": "7372", "Layoff_Risk_Score": 41, "Target_Customers": 50},
    {"Employer_ID": "EMP_009", "Name": "Lakeside Insurance Mutual", "Industry": "Insurance",       "SIC": "6311", "Layoff_Risk_Score": 19, "Target_Customers": 45},
    {"Employer_ID": "EMP_010", "Name": "Iron Gate Construction",    "Industry": "Construction",    "SIC": "1542", "Layoff_Risk_Score": 66, "Target_Customers": 55},
    {"Employer_ID": "EMP_011", "Name": "Greenfield Agri Partners",  "Industry": "Agriculture",     "SIC": "0191", "Layoff_Risk_Score": 52, "Target_Customers": 30},
    {"Employer_ID": "EMP_012", "Name": "Metro Transit Authority",   "Industry": "Transportation",  "SIC": "4111", "Layoff_Risk_Score": 33, "Target_Customers": 40},
    {"Employer_ID": "EMP_013", "Name": "Oakwood Municipal Gov",     "Industry": "Public Sector",   "SIC": "9199", "Layoff_Risk_Score": 12, "Target_Customers": 50},
    {"Employer_ID": "EMP_014", "Name": "Pulse Fitness Holdings",    "Industry": "Consumer Services","SIC": "7991", "Layoff_Risk_Score": 58, "Target_Customers": 25},
]

EMPLOYER_BY_NAME = {e["Name"]: e for e in NAMED_EMPLOYERS}

NAMED_COUNTERPARTIES = [
    "Horizon Wire Clearing LLC",
    "Pacific Trade Desk",
    "Midwest Settlement Partners",
    "Atlas Remittance Services",
    "Northstar Beneficiary Trust",
]

# ============================================================================
# DATE CONFIGURATION
# ============================================================================

_argp = argparse.ArgumentParser(add_help=False)
_argp.add_argument("--date-now", metavar="YYYY-MM-DD", default=None)
_pre_args, _ = _argp.parse_known_args()
DATE_NOW = (
    datetime.strptime(_pre_args.date_now, "%Y-%m-%d")
    if _pre_args.date_now
    else datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
)

DATE_HISTORY_START     = DATE_NOW - timedelta(days=3650)   # 10 years — oldest records
DATE_PORTFOLIO_START   = DATE_NOW - timedelta(days=1825)   # 5 years — general account range
DATE_RECENT_YEAR_START = DATE_NOW - timedelta(days=365)    # 1 year — recent activity
DATE_SIGNAL_START      = DATE_NOW - timedelta(days=90)     # velocity / churn signal onset
DATE_COMPLAINT_START   = DATE_NOW - timedelta(days=60)     # CRM complaint escalation
DATE_EMPLOYMENT_RISK   = DATE_NOW - timedelta(days=45)     # employer risk uptick

# ============================================================================
# MERCHANT / CATEGORY REFERENCE DATA
# ============================================================================

MERCHANT_CATEGORIES = {
    "Grocery/Supermarket": {"mcc": "5411", "avg_amount": (35, 180)},
    "Gas Station":         {"mcc": "5541", "avg_amount": (30, 85)},
    "Restaurant":          {"mcc": "5812", "avg_amount": (15, 120)},
    "Pharmacy":            {"mcc": "5912", "avg_amount": (20, 150)},
    "Online Retail":       {"mcc": "5999", "avg_amount": (25, 300)},
    "Utilities":           {"mcc": "4900", "avg_amount": (60, 300)},
    "Travel/Airline":      {"mcc": "4511", "avg_amount": (120, 900)},
    "Cash Advance":        {"mcc": "6010", "avg_amount": (50, 400)},
    "Streaming/Digital":   {"mcc": "5815", "avg_amount": (8, 45)},
}

# ============================================================================
# HELPER FUNCTIONS — generic; no use-case-specific logic here
# ============================================================================

def generate_ssn():
    return f"{random.randint(100, 899)}-{random.randint(10, 99)}-{random.randint(1000, 9999)}"

def generate_device_uuid():
    return str(uuid.uuid4())

def generate_public_ip():
    first = random.choice([24, 45, 67, 98, 104, 142, 172, 184, 199, 208])
    return f"{first}.{random.randint(1,254)}.{random.randint(1,254)}.{random.randint(1,254)}"

def generate_structured_address():
    street   = fake.street_address()
    city     = fake.city()
    state    = fake.state_abbr()
    zip_code = fake.zipcode()
    return {
        "Street":       street,
        "City":         city,
        "State":        state,
        "Zip":          zip_code,
        "Full_Address": f"{street}, {city}, {state} {zip_code}",
    }

def random_date_between(start_date, end_date):
    delta = (end_date - start_date).days
    if delta <= 0:
        return start_date
    return start_date + timedelta(days=random.randint(0, delta))

def random_datetime_between(start_date, end_date):
    delta = int((end_date - start_date).total_seconds())
    if delta <= 0:
        return start_date
    return start_date + timedelta(seconds=random.randint(0, delta))

def make_entity_id(prefix="ENT"):
    """Generate a short random alphanumeric entity ID."""
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789"
    return prefix + "_" + "".join(random.choices(chars, k=8))

def _sentiment_label(score):
    if score >= 4:
        return "Positive"
    if score == 3:
        return "Neutral"
    return "Negative"

# ============================================================================
# POPULATION GENERATOR
# ============================================================================
# Returns: (all_entities, household_clusters, employer_assignments)

def generate_entity_population(num_background=1997, num_clusters=36):
    """
    Build the master list of all entities (customers / borrowers / etc.).
    Hero entity and related network are injected first with fixed IDs.
    The remainder is randomly generated to fill the population target.

    Returns
    -------
    all_entities       : list[dict]  — every entity in the dataset
    household_clusters : dict        — cluster_id -> list of entity_IDs
    employer_assignments: dict       — entity_id -> employer record
    """
    all_entities   = []
    household_clusters  = {}
    employer_assignments = {}

    # --- Hero + related network ---
    hero_cluster = [HERO_ENTITY] + HERO_RELATED
    household_clusters[HERO_CLUSTER_ID] = [e["Entity_ID"] for e in hero_cluster]
    for e in hero_cluster:
        all_entities.append(e)
        emp = EMPLOYER_BY_NAME.get(e.get("Employer", ""))
        if emp:
            employer_assignments[e["Entity_ID"]] = emp

    # Bias background population toward Apex / Heartland so concentration
    # questions have enough peers at high-layoff employers.
    weighted_employers = []
    for emp in NAMED_EMPLOYERS:
        weight = max(1, emp["Target_Customers"] // 10)
        weighted_employers.extend([emp] * weight)

    NUM_BACKGROUND_ENTITIES = num_background
    NUM_CLUSTERS = max(1, num_clusters)

    cluster_addresses = [generate_structured_address() for _ in range(NUM_CLUSTERS)]

    cluster_members = defaultdict(list)
    remaining = NUM_BACKGROUND_ENTITIES
    cluster_idx = 0

    while remaining > 0:
        cluster_id = f"HH{cluster_idx:03d}"
        size = min(random.randint(2, 4), remaining)
        shared_addr = cluster_addresses[cluster_idx % len(cluster_addresses)]

        for member_rank in range(size):
            eid = f"HH{cluster_idx:03d}_{(member_rank+1):02d}"
            emp = random.choice(weighted_employers) if weighted_employers else None

            entity = {
                "Entity_ID":     eid,
                "Full_Name":     fake.name(),
                "DOB":           random_date_between(
                                     DATE_NOW - timedelta(days=365*70),
                                     DATE_NOW - timedelta(days=365*22)
                                 ).strftime("%Y-%m-%d"),
                "SSN":           generate_ssn(),
                "Credit_Score":  random.randint(580, 820),
                "Email":         fake.email(),
                "Phone":         fake.phone_number(),
                "Address_Street":shared_addr["Street"],
                "Address_City":  shared_addr["City"],
                "Address_State": shared_addr["State"],
                "Address_Zip":   shared_addr["Zip"],
                "Employer":      emp["Name"] if emp else "Self-Employed",
                "Entity_Since":  random_date_between(
                                     DATE_HISTORY_START,
                                     DATE_PORTFOLIO_START
                                 ).strftime("%Y-%m-%d"),
                "Risk_Rating":   random.choice(["Low", "Low", "Low", "Medium", "High"]),
                "Role":          "Background",
            }
            all_entities.append(entity)
            cluster_members[cluster_id].append(eid)
            if emp:
                employer_assignments[eid] = emp

        household_clusters[cluster_id] = cluster_members[cluster_id]
        remaining -= size
        cluster_idx += 1

    return all_entities, household_clusters, employer_assignments


# ============================================================================
# SOURCE SYSTEM GENERATORS
# ============================================================================

def generate_kyc_cdd_system(all_entities, household_clusters):
    """Identity anchor — one record per entity; shared address = household breadcrumb."""
    records = []
    entity_to_cluster = {}
    for cid, members in household_clusters.items():
        for eid in members:
            entity_to_cluster[eid] = cid

    for idx, e in enumerate(all_entities):
        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        records.append({
            "KYC_ID":         f"KYC_{idx:05d}",
            "Customer_ID":    e["Entity_ID"],
            "Full_Name":      e["Full_Name"],
            "DOB":            e["DOB"],
            "SSN":            e["SSN"],
            "Address_Street": e["Address_Street"],
            "Address_City":   e["Address_City"],
            "Address_State":  e["Address_State"],
            "Address_Zip":    e["Address_Zip"],
            "Address":        f"{e['Address_Street']}, {e['Address_City']}, {e['Address_State']} {e['Address_Zip']}",
            "Email":          e["Email"],
            "Phone":          e["Phone"],
            "Risk_Rating":    e.get("Risk_Rating", "Low"),
            "Entity_Since":   e.get("Entity_Since", DATE_NOW.strftime("%Y-%m-%d")),
            "KYC_Status":     "Approved",
            "Document_Type":  random.choice(["Drivers License", "Passport", "State ID"]),
            "Document_Expiry": (DATE_NOW + timedelta(days=random.randint(90, 1200))).strftime("%Y-%m-%d"),
            "PEP_Flag":       False,
            "ID_Verification_Score": 92 if is_hero else random.randint(70, 99),
            "Cluster_ID":     entity_to_cluster.get(e["Entity_ID"], ""),
        })
    return records


def generate_core_banking_system(all_entities):
    """
    Accounts per entity. Hero holds Checking + Auto Loan only (product gap:
    no Savings / Investment / Mortgage) for Act / cross-sell questions.
    """
    ACCOUNT_TYPES = ["Checking", "Savings", "Money Market", "CD", "Credit Card"]

    records = []
    acct_counter = 90000
    hero_accounts = []

    for e in all_entities:
        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        is_related = e["Entity_ID"] in {r["Entity_ID"] for r in HERO_RELATED}

        if is_hero:
            account_specs = [
                ("Checking", 4280.55, "2015-04-10"),
                ("Auto Loan", -14250.00, "2022-06-01"),
            ]
        elif is_related and e["Entity_ID"] == "C360_REL_002":
            account_specs = [
                ("Checking", round(random.uniform(2000, 12000), 2),
                 random_date_between(DATE_HISTORY_START, DATE_PORTFOLIO_START).strftime("%Y-%m-%d")),
                ("Savings", round(random.uniform(5000, 30000), 2),
                 random_date_between(DATE_HISTORY_START, DATE_PORTFOLIO_START).strftime("%Y-%m-%d")),
            ]
        else:
            n_accounts = random.randint(1, 3)
            account_specs = [
                (
                    random.choice(ACCOUNT_TYPES),
                    round(random.uniform(100, 50000), 2),
                    random_date_between(DATE_HISTORY_START, DATE_PORTFOLIO_START).strftime("%Y-%m-%d"),
                )
                for _ in range(n_accounts)
            ]

        for acct_type, balance, opened in account_specs:
            acct_id = f"ACCT_{acct_counter}"
            acct_counter += 1
            rec = {
                "Account_ID":     acct_id,
                "Customer_ID":    e["Entity_ID"],
                "Account_Type":   acct_type,
                "Balance":        balance,
                "Opened_Date":    opened,
                "Account_Status": "Active",
                "Branch_ID":      "BR_012" if is_hero else f"BR_{random.randint(1, 30):03d}",
                "Product_Code":   {
                    "Checking": "DDA",
                    "Savings": "SAV",
                    "Money Market": "MMA",
                    "CD": "CD",
                    "Credit Card": "CCD",
                    "Auto Loan": "ALN",
                }.get(acct_type, "OTH"),
                "Interest_Rate":  round(random.uniform(0.01, 0.065), 4) if acct_type != "Checking" else 0.0001,
            }
            records.append(rec)
            if is_hero:
                hero_accounts.append(rec)

    return records


def generate_crm_system(all_entities, kyc_records):
    """CRM history — hero shows a declining satisfaction arc ending in complaints."""
    records = []
    counter = 0

    INTERACTION_TYPES = ["Phone Call", "Branch Visit", "Chat", "Email", "Complaint"]
    HERO_SUBJECTS = [
        "Fee dispute on checking account",
        "Asked about rate match on auto loan",
        "Complaint — long hold time",
        "Considering moving deposits elsewhere",
        "Follow-up on unresolved fee waiver",
        "Threat to close relationship",
    ]

    for e in all_entities:
        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        n_interactions = 6 if is_hero else random.randint(1, 6)
        base_score = random.randint(3, 5)

        for i in range(n_interactions):
            if is_hero:
                score = max(1, 5 - i)
                inter_type = "Complaint" if i >= 3 else INTERACTION_TYPES[i % 4]
                subject = HERO_SUBJECTS[i]
                # Fixed chronological spacing so the declining arc sorts cleanly
                span_days = (DATE_NOW - DATE_RECENT_YEAR_START).days
                inter_date = DATE_RECENT_YEAR_START + timedelta(
                    days=int(span_days * (i + 1) / (n_interactions + 1))
                )
            else:
                score = max(1, base_score - (1 if i == n_interactions - 1 and random.random() < 0.2 else 0))
                inter_type = random.choice(INTERACTION_TYPES)
                subject = fake.sentence(nb_words=6)
                inter_date = random_date_between(DATE_RECENT_YEAR_START, DATE_NOW)

            records.append({
                "Interaction_ID":   f"CRM_{counter:06d}",
                "Customer_ID":      e["Entity_ID"],
                "Customer_Name":    e["Full_Name"],
                "Interaction_Date": inter_date.strftime("%Y-%m-%d"),
                "Interaction_Type": inter_type,
                "Channel":          random.choice(["Contact Center", "Branch", "Mobile App", "Web"]),
                "Subject":          subject,
                "Notes":            fake.sentence(nb_words=12),
                "Agent_ID":         f"AGT_{random.randint(100, 999)}",
                "Resolution_Status": "Open" if is_hero and i >= 4 else random.choice(["Resolved", "Resolved", "Pending"]),
                "Customer_Sentiment": {
                    "Satisfaction_Score":  score,
                    "Sentiment_Analysis":  _sentiment_label(score),
                },
                "Churn_Risk_Flag":  is_hero and score <= 2,
            })
            counter += 1

    return sorted(records, key=lambda x: x["Interaction_Date"])


def generate_transaction_monitoring_system(core_banking_accounts):
    """
    Transaction history — hero spend velocity drops sharply at DATE_SIGNAL_START.
    Only debit/spend accounts (Checking, Credit Card) get card-like activity.
    """
    spend_types = {"Checking", "Credit Card"}
    accounts = [a for a in core_banking_accounts if a["Account_Type"] in spend_types]
    records = []
    counter = 0

    for acct in accounts:
        acct_id = acct["Account_ID"]
        entity_id = acct["Customer_ID"]
        is_hero = entity_id == HERO_ENTITY["Entity_ID"]

        # Hero: busy pre-signal life, sharp drop after DATE_SIGNAL_START
        pre_signal_count  = 48 if is_hero else random.randint(10, 40)
        post_signal_count = 6  if is_hero else random.randint(5, 25)

        for period_start, period_end, n_txn in [
            (DATE_HISTORY_START, DATE_SIGNAL_START, pre_signal_count),
            (DATE_SIGNAL_START,  DATE_NOW,          post_signal_count),
        ]:
            for _ in range(n_txn):
                cat  = random.choice(list(MERCHANT_CATEGORIES.keys()))
                info = MERCHANT_CATEGORIES[cat]
                lo, hi = info["avg_amount"]
                amount = round(random.uniform(lo, hi), 2)
                # Hero post-signal: smaller ticket sizes as engagement fades
                if is_hero and period_start >= DATE_SIGNAL_START:
                    amount = round(amount * random.uniform(0.35, 0.65), 2)

                records.append({
                    "Transaction_ID":    f"TMS_{counter:07d}",
                    "Account_ID":        acct_id,
                    "Customer_ID":       entity_id,
                    "Transaction_Date":  random_datetime_between(
                                             period_start, period_end
                                         ).strftime("%Y-%m-%d %H:%M:%S"),
                    "Amount":            amount,
                    "MCC":               info["mcc"],
                    "Merchant_Category": cat,
                    "Merchant_Name":     fake.company(),
                    "Transaction_Type":  "Debit",
                    "Status":            "Settled",
                    "Channel":           random.choice(["POS", "Online", "Mobile", "ATM"]),
                    "Risk_Score":        random.randint(1, 25) if not is_hero else random.randint(5, 40),
                    "Alert_Flag":        False,
                })
                counter += 1

    return sorted(records, key=lambda x: x["Transaction_Date"])


def generate_loan_origination_system(all_entities, core_banking_accounts):
    """Loan book — hero has an auto loan; peers provide concentration context."""
    accounts_by_customer = defaultdict(list)
    for a in core_banking_accounts:
        accounts_by_customer[a["Customer_ID"]].append(a)

    records = []
    counter = 0
    loan_products = ["Auto Loan", "Mortgage", "Personal Loan", "HELOC"]

    for e in all_entities:
        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        customer_accts = accounts_by_customer.get(e["Entity_ID"], [])
        loan_accts = [a for a in customer_accts if a["Account_Type"] in {"Auto Loan", "Credit Card"}]

        if is_hero:
            linked = next((a for a in customer_accts if a["Account_Type"] == "Auto Loan"), None)
            records.append({
                "Loan_ID":            f"LOAN_{counter:06d}",
                "Customer_ID":        e["Entity_ID"],
                "Account_ID":         linked["Account_ID"] if linked else None,
                "Product_Type":       "Auto Loan",
                "Original_Amount":    28500.00,
                "Current_Balance":    abs(linked["Balance"]) if linked else 14250.00,
                "Interest_Rate":      0.0699,
                "Origination_Date":   "2022-06-01",
                "Maturity_Date":      "2027-06-01",
                "Payment_Status":     "Current",
                "DTI_Ratio":          0.34,
                "Collateral_Type":    "Vehicle",
                "Underwriter_ID":     "UW_441",
                "Employer_At_Origination": e["Employer"],
            })
            counter += 1
        elif random.random() < 0.22:
            product = random.choice(loan_products)
            orig = random_date_between(DATE_PORTFOLIO_START, DATE_RECENT_YEAR_START)
            amount = round(random.uniform(5000, 350000), 2)
            records.append({
                "Loan_ID":            f"LOAN_{counter:06d}",
                "Customer_ID":        e["Entity_ID"],
                "Account_ID":         loan_accts[0]["Account_ID"] if loan_accts else None,
                "Product_Type":       product,
                "Original_Amount":    amount,
                "Current_Balance":    round(amount * random.uniform(0.2, 0.9), 2),
                "Interest_Rate":      round(random.uniform(0.039, 0.119), 4),
                "Origination_Date":   orig.strftime("%Y-%m-%d"),
                "Maturity_Date":      (orig + timedelta(days=random.randint(365, 3650))).strftime("%Y-%m-%d"),
                "Payment_Status":     random.choice(["Current", "Current", "Current", "30 DPD", "Paid Off"]),
                "DTI_Ratio":          round(random.uniform(0.15, 0.48), 2),
                "Collateral_Type":    {"Auto Loan": "Vehicle", "Mortgage": "Real Estate", "HELOC": "Real Estate"}.get(product, "Unsecured"),
                "Underwriter_ID":     f"UW_{random.randint(100, 999)}",
                "Employer_At_Origination": e["Employer"],
            })
            counter += 1

    return records


def generate_digital_banking_platform(all_entities):
    """Digital sessions — hero + Jordan share a device UUID (graph breadcrumb)."""
    records = []
    counter = 0
    for e in all_entities:
        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        is_jordan = e["Entity_ID"] == "C360_REL_003"
        n_sessions = (18 if is_hero else 10 if is_jordan else random.randint(2, 12))

        for i in range(n_sessions):
            if is_hero or is_jordan:
                device_id = HERO_DEVICE_ID
                ip = HERO_PUBLIC_IP
                # Hero logins drop after signal start
                if is_hero and i >= 12:
                    session_dt = random_datetime_between(DATE_SIGNAL_START, DATE_NOW)
                else:
                    session_dt = random_datetime_between(DATE_RECENT_YEAR_START, DATE_NOW)
            else:
                device_id = generate_device_uuid()
                ip = generate_public_ip()
                session_dt = random_datetime_between(DATE_RECENT_YEAR_START, DATE_NOW)

            records.append({
                "Session_ID":     f"DIG_{counter:07d}",
                "Customer_ID":    e["Entity_ID"],
                "Session_Start":  session_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "Channel":        random.choice(["Mobile App", "Web Banking"]),
                "Device_ID":      device_id,
                "Device_Type":    random.choice(["iOS", "Android", "Desktop"]),
                "Public_IP":      ip,
                "Login_Success":  True,
                "Actions":        random.choice([
                    "Balance Check", "Transfer", "Bill Pay", "Statement Download", "Profile Update"
                ]),
            })
            counter += 1

    return sorted(records, key=lambda x: x["Session_Start"])


def generate_employment_verification_service(all_entities, employer_assignments):
    """Employment verification — hero employer risk spikes near DATE_EMPLOYMENT_RISK."""
    records = []
    counter = 0

    for e in all_entities:
        emp = employer_assignments.get(e["Entity_ID"]) or EMPLOYER_BY_NAME.get(e.get("Employer", ""))
        if not emp:
            continue

        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        verified_on = (
            random_date_between(DATE_EMPLOYMENT_RISK, DATE_NOW)
            if is_hero
            else random_date_between(DATE_RECENT_YEAR_START, DATE_NOW)
        )
        layoff = emp["Layoff_Risk_Score"]
        if is_hero:
            # Recent verification reflects elevated risk at Apex
            status = "Employed - At Risk"
            income = 78500.00
        else:
            status = "Employed" if layoff < 60 else random.choice(["Employed", "Employed - At Risk"])
            income = round(random.uniform(32000, 160000), 2)

        records.append({
            "Verification_ID":   f"EMPV_{counter:06d}",
            "Customer_ID":       e["Entity_ID"],
            "Employer_ID":       emp["Employer_ID"],
            "Employer_Name":     emp["Name"],
            "Industry":          emp["Industry"],
            "SIC":               emp["SIC"],
            "Layoff_Risk_Score": layoff,
            "Employment_Status": status,
            "Annual_Income":     income,
            "Verified_Date":     verified_on.strftime("%Y-%m-%d"),
            "Job_Title":         "Operations Manager" if is_hero else fake.job(),
            "Tenure_Months":     132 if is_hero else random.randint(6, 240),
        })
        counter += 1

    return records


def generate_wire_transfer_system(core_banking_accounts, all_entities):
    """Outbound wires — sparse for most; hero has a recent large wire (exit signal)."""
    entity_by_id = {e["Entity_ID"]: e for e in all_entities}
    checking = [a for a in core_banking_accounts if a["Account_Type"] == "Checking"]
    records = []
    counter = 0

    for acct in checking:
        entity_id = acct["Customer_ID"]
        is_hero = entity_id == HERO_ENTITY["Entity_ID"]
        n_wires = 2 if is_hero else (1 if random.random() < 0.08 else 0)

        for i in range(n_wires):
            if is_hero and i == 1:
                wire_dt = random_datetime_between(DATE_SIGNAL_START, DATE_NOW)
                amount = round(random.uniform(4500, 8000), 2)
                counterparty = "First Horizon Credit Union"
                purpose = "External account funding"
            else:
                wire_dt = random_datetime_between(DATE_RECENT_YEAR_START, DATE_NOW)
                amount = round(random.uniform(500, 15000), 2)
                counterparty = random.choice(NAMED_COUNTERPARTIES)
                purpose = random.choice(["Family support", "Vendor payment", "Investment transfer", "Escrow"])

            records.append({
                "Wire_ID":           f"WIRE_{counter:06d}",
                "Account_ID":        acct["Account_ID"],
                "Customer_ID":       entity_id,
                "Customer_Name":     entity_by_id[entity_id]["Full_Name"],
                "Wire_Date":         wire_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "Amount":            amount,
                "Direction":         "Outbound",
                "Counterparty_Name": counterparty,
                "Counterparty_Bank": fake.company() + " Bank",
                "Purpose":           purpose,
                "Status":            "Completed",
                "OFAC_Cleared":      True,
            })
            counter += 1

    return sorted(records, key=lambda x: x["Wire_Date"])


def generate_beneficiary_registry(core_banking_accounts, all_entities):
    """Beneficiaries — Dana is POD on Marcus’s checking (household edge)."""
    entity_by_id = {e["Entity_ID"]: e for e in all_entities}
    records = []
    counter = 0

    for acct in core_banking_accounts:
        entity_id = acct["Customer_ID"]
        is_hero = entity_id == HERO_ENTITY["Entity_ID"]

        if is_hero and acct["Account_Type"] == "Checking":
            dana = entity_by_id["C360_REL_002"]
            records.append({
                "Beneficiary_ID":   f"BEN_{counter:06d}",
                "Account_ID":       acct["Account_ID"],
                "Owner_Customer_ID": entity_id,
                "Beneficiary_Name": dana["Full_Name"],
                "Beneficiary_Customer_ID": dana["Entity_ID"],
                "Relationship":     "Spouse",
                "Allocation_Pct":   100,
                "Added_Date":       "2017-03-12",
                "Status":           "Active",
            })
            counter += 1
        elif acct["Account_Type"] in {"Savings", "CD", "Money Market"} and random.random() < 0.15:
            records.append({
                "Beneficiary_ID":   f"BEN_{counter:06d}",
                "Account_ID":       acct["Account_ID"],
                "Owner_Customer_ID": entity_id,
                "Beneficiary_Name": fake.name(),
                "Beneficiary_Customer_ID": None,
                "Relationship":     random.choice(["Spouse", "Child", "Sibling", "Trust", "Other"]),
                "Allocation_Pct":   100,
                "Added_Date":       random_date_between(DATE_PORTFOLIO_START, DATE_NOW).strftime("%Y-%m-%d"),
                "Status":           "Active",
            })
            counter += 1

    return records


def generate_credit_bureau_interface(all_entities):
    """Bureau snapshots — hero score softens after signal start."""
    records = []
    counter = 0

    for e in all_entities:
        is_hero = e["Entity_ID"] == HERO_ENTITY["Entity_ID"]
        base = e.get("Credit_Score", 700)

        snapshots = 2 if is_hero else (1 if random.random() < 0.35 else 0)
        for i in range(snapshots):
            if is_hero:
                pull_date = DATE_RECENT_YEAR_START if i == 0 else DATE_SIGNAL_START + timedelta(days=30)
                score = base if i == 0 else base - 28
            else:
                pull_date = random_date_between(DATE_RECENT_YEAR_START, DATE_NOW)
                score = base + random.randint(-15, 15)

            records.append({
                "Bureau_Pull_ID":   f"CB_{counter:06d}",
                "Customer_ID":      e["Entity_ID"],
                "Pull_Date":        pull_date.strftime("%Y-%m-%d"),
                "Bureau":           random.choice(["Experian", "Equifax", "TransUnion"]),
                "Credit_Score":     max(300, min(850, score)),
                "Inquiries_12mo":   4 if is_hero and i == 1 else random.randint(0, 5),
                "Open_Tradelines":  random.randint(2, 12),
                "Utilization_Pct":  round(0.62 if is_hero and i == 1 else random.uniform(0.05, 0.55), 2),
                "Delinquencies_24mo": 0 if not (is_hero and i == 1) else 1,
            })
            counter += 1

    return sorted(records, key=lambda x: x["Pull_Date"])


def generate_ach_processing_system(core_banking_accounts):
    """ACH — payroll credits; hero payroll continues but discretionary debits thin out."""
    checking = [a for a in core_banking_accounts if a["Account_Type"] == "Checking"]
    records = []
    counter = 0

    for acct in checking:
        entity_id = acct["Customer_ID"]
        is_hero = entity_id == HERO_ENTITY["Entity_ID"]
        n_credits = 24 if is_hero else random.randint(6, 24)
        n_debits = 4 if is_hero else random.randint(2, 16)

        for i in range(n_credits):
            # Biweekly-ish payroll across the recent year
            day_offset = int((365 / max(n_credits, 1)) * i)
            ach_dt = DATE_RECENT_YEAR_START + timedelta(days=min(day_offset, 364))
            records.append({
                "ACH_ID":         f"ACH_{counter:07d}",
                "Account_ID":     acct["Account_ID"],
                "Customer_ID":    entity_id,
                "ACH_Date":       ach_dt.strftime("%Y-%m-%d"),
                "Amount":         3019.23 if is_hero else round(random.uniform(800, 6000), 2),
                "Direction":      "Credit",
                "SEC_Code":       "PPD",
                "Company_Name":   HERO_ENTITY["Employer"] if is_hero else fake.company(),
                "Description":    "PAYROLL",
                "Status":         "Settled",
            })
            counter += 1

        for i in range(n_debits):
            if is_hero:
                ach_dt = random_date_between(DATE_RECENT_YEAR_START, DATE_SIGNAL_START)
            else:
                ach_dt = random_date_between(DATE_RECENT_YEAR_START, DATE_NOW)
            records.append({
                "ACH_ID":         f"ACH_{counter:07d}",
                "Account_ID":     acct["Account_ID"],
                "Customer_ID":    entity_id,
                "ACH_Date":       ach_dt.strftime("%Y-%m-%d"),
                "Amount":         round(random.uniform(25, 400), 2),
                "Direction":      "Debit",
                "SEC_Code":       random.choice(["PPD", "WEB", "TEL"]),
                "Company_Name":   fake.company(),
                "Description":    random.choice(["UTIL PAY", "INS PREM", "STREAMING", "GYM"]),
                "Status":         "Settled",
            })
            counter += 1

    return sorted(records, key=lambda x: x["ACH_Date"])


def generate_card_processing_system(core_banking_accounts):
    """Card authorizations — mirrors TMS hero velocity drop on carded spend."""
    card_accounts = [a for a in core_banking_accounts if a["Account_Type"] in {"Checking", "Credit Card"}]
    records = []
    counter = 0

    for acct in card_accounts:
        entity_id = acct["Customer_ID"]
        is_hero = entity_id == HERO_ENTITY["Entity_ID"]
        if not is_hero and random.random() > 0.4:
            continue

        pre_count = 30 if is_hero else random.randint(8, 25)
        post_count = 4 if is_hero else random.randint(3, 15)

        for period_start, period_end, n in [
            (DATE_RECENT_YEAR_START, DATE_SIGNAL_START, pre_count),
            (DATE_SIGNAL_START, DATE_NOW, post_count),
        ]:
            for _ in range(n):
                cat = random.choice(list(MERCHANT_CATEGORIES.keys()))
                info = MERCHANT_CATEGORIES[cat]
                lo, hi = info["avg_amount"]
                records.append({
                    "Auth_ID":          f"CARD_{counter:07d}",
                    "Account_ID":       acct["Account_ID"],
                    "Customer_ID":      entity_id,
                    "Auth_Date":        random_datetime_between(period_start, period_end).strftime("%Y-%m-%d %H:%M:%S"),
                    "Amount":           round(random.uniform(lo, hi), 2),
                    "MCC":              info["mcc"],
                    "Merchant_Category": cat,
                    "Merchant_Name":    fake.company(),
                    "Card_Last4":       "0199" if is_hero else f"{random.randint(1000, 9999)}",
                    "Auth_Status":      random.choice(["Approved", "Approved", "Approved", "Declined"]),
                    "Pos_Entry_Mode":   random.choice(["Chip", "Contactless", "E-commerce", "Swipe"]),
                })
                counter += 1

    return sorted(records, key=lambda x: x["Auth_Date"])


def generate_employer_reference():
    """Static employer dimension for concentration analytics."""
    return [dict(e) for e in NAMED_EMPLOYERS]


# ============================================================================
# DATE CLAMPING UTILITY — leave as-is
# ============================================================================

def clamp_json_dates(records, ceiling_date):
    """
    Walk every string value in a list of dicts (recursively) and clamp any
    date/datetime that would land beyond ceiling_date back to ceiling_date.
    Apply to all transaction systems. Do NOT apply to systems that use future
    dates intentionally (e.g. loan maturity, KYC expiry).
    """
    ceiling_str = ceiling_date.strftime("%Y-%m-%d")

    def _clamp(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                obj[k] = _clamp(v)
        elif isinstance(obj, list):
            return [_clamp(i) for i in obj]
        elif isinstance(obj, str) and len(obj) >= 10:
            m = re.match(r'^(\d{4}-\d{2}-\d{2})', obj)
            if m and m.group(1) > ceiling_str:
                return ceiling_str + obj[10:]
        return obj

    return [_clamp(r) for r in records]


def _write_json(path, records):
    with open(path, "w") as f:
        json.dump(records, f, indent=2)


# ============================================================================
# MAIN ORCHESTRATOR
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="KG Demo — Customer 360 Dataset Generator")
    parser.add_argument("--date-now", type=str, default=None,
                        help="Override today's date (YYYY-MM-DD). Defaults to actual today.")
    parser.add_argument("--output-dir", type=str, default=None,
                        help="Directory for JSON outputs (default: ./kg_demo_data next to this script).")
    parser.add_argument("--smoke", action="store_true",
                        help="Generate a tiny population for quick validation.")
    args = parser.parse_args()

    global DATE_NOW, DATE_HISTORY_START, DATE_PORTFOLIO_START
    global DATE_RECENT_YEAR_START, DATE_SIGNAL_START
    global DATE_COMPLAINT_START, DATE_EMPLOYMENT_RISK

    if args.date_now:
        DATE_NOW = datetime.strptime(args.date_now, "%Y-%m-%d")
    else:
        DATE_NOW = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)

    DATE_HISTORY_START     = DATE_NOW - timedelta(days=3650)
    DATE_PORTFOLIO_START   = DATE_NOW - timedelta(days=1825)
    DATE_RECENT_YEAR_START = DATE_NOW - timedelta(days=365)
    DATE_SIGNAL_START      = DATE_NOW - timedelta(days=90)
    DATE_COMPLAINT_START   = DATE_NOW - timedelta(days=60)
    DATE_EMPLOYMENT_RISK   = DATE_NOW - timedelta(days=45)

    TOTAL_STEPS = 13

    print("=" * 70)
    print("  KG Demo — Customer 360 Dataset Generator")
    print(f"  DATE_NOW = {DATE_NOW.strftime('%Y-%m-%d')}")
    print("=" * 70)

    OUTPUT_DIR = Path(args.output_dir) if args.output_dir else Path(__file__).parent / "kg_demo_data"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[1/{TOTAL_STEPS}] Generating entity population...")
    if args.smoke:
        all_entities, household_clusters, employer_assignments = generate_entity_population(
            num_background=17, num_clusters=5
        )
    else:
        all_entities, household_clusters, employer_assignments = generate_entity_population()
    print(f"       {len(all_entities):,} entities, {len(household_clusters)} household clusters")

    print(f"[2/{TOTAL_STEPS}] Generating kyc_cdd_system.json ...")
    kyc_records = generate_kyc_cdd_system(all_entities, household_clusters)
    _write_json(OUTPUT_DIR / "kyc_cdd_system.json", kyc_records)
    print(f"       {len(kyc_records):,} KYC records")

    print(f"[3/{TOTAL_STEPS}] Generating core_banking_system.json ...")
    core_banking = generate_core_banking_system(all_entities)
    _write_json(OUTPUT_DIR / "core_banking_system.json", core_banking)
    print(f"       {len(core_banking):,} accounts")

    print(f"[4/{TOTAL_STEPS}] Generating crm_system.json ...")
    crm_records = generate_crm_system(all_entities, kyc_records)
    _write_json(OUTPUT_DIR / "crm_system.json", crm_records)
    print(f"       {len(crm_records):,} CRM interactions")

    print(f"[5/{TOTAL_STEPS}] Generating transaction_monitoring_system.json ...")
    tms_records = generate_transaction_monitoring_system(core_banking)
    _write_json(OUTPUT_DIR / "transaction_monitoring_system.json", clamp_json_dates(tms_records, DATE_NOW))
    print(f"       {len(tms_records):,} transactions")

    print(f"[6/{TOTAL_STEPS}] Generating loan_origination_system.json ...")
    loan_records = generate_loan_origination_system(all_entities, core_banking)
    _write_json(OUTPUT_DIR / "loan_origination_system.json", loan_records)
    print(f"       {len(loan_records):,} loans")

    print(f"[7/{TOTAL_STEPS}] Generating digital_banking_platform.json ...")
    dig_records = generate_digital_banking_platform(all_entities)
    _write_json(OUTPUT_DIR / "digital_banking_platform.json", clamp_json_dates(dig_records, DATE_NOW))
    print(f"       {len(dig_records):,} sessions")

    print(f"[8/{TOTAL_STEPS}] Generating employment_verification_service.json ...")
    emp_records = generate_employment_verification_service(all_entities, employer_assignments)
    _write_json(OUTPUT_DIR / "employment_verification_service.json", emp_records)
    print(f"       {len(emp_records):,} employment verifications")

    print(f"[9/{TOTAL_STEPS}] Generating wire_transfer_system.json ...")
    wire_records = generate_wire_transfer_system(core_banking, all_entities)
    _write_json(OUTPUT_DIR / "wire_transfer_system.json", clamp_json_dates(wire_records, DATE_NOW))
    print(f"       {len(wire_records):,} wires")

    print(f"[10/{TOTAL_STEPS}] Generating beneficiary_registry.json ...")
    ben_records = generate_beneficiary_registry(core_banking, all_entities)
    _write_json(OUTPUT_DIR / "beneficiary_registry.json", ben_records)
    print(f"       {len(ben_records):,} beneficiaries")

    print(f"[11/{TOTAL_STEPS}] Generating credit_bureau_interface.json ...")
    cb_records = generate_credit_bureau_interface(all_entities)
    _write_json(OUTPUT_DIR / "credit_bureau_interface.json", cb_records)
    print(f"       {len(cb_records):,} bureau pulls")

    print(f"[12/{TOTAL_STEPS}] Generating ach_processing_system.json ...")
    ach_records = generate_ach_processing_system(core_banking)
    _write_json(OUTPUT_DIR / "ach_processing_system.json", clamp_json_dates(ach_records, DATE_NOW))
    print(f"       {len(ach_records):,} ACH records")

    print(f"[13/{TOTAL_STEPS}] Generating card_processing_system.json + employer_reference.json ...")
    card_records = generate_card_processing_system(core_banking)
    _write_json(OUTPUT_DIR / "card_processing_system.json", clamp_json_dates(card_records, DATE_NOW))
    _write_json(OUTPUT_DIR / "employer_reference.json", generate_employer_reference())
    print(f"       {len(card_records):,} card auths, {len(NAMED_EMPLOYERS)} employers")

    print("=" * 70)
    print("  Done. JSON files written to:", OUTPUT_DIR)
    print("=" * 70)


if __name__ == "__main__":
    main()
