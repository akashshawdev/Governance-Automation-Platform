#!/usr/bin/env python
"""
Seed script — populates the database with realistic demo data.
Usage: docker compose exec api python scripts/seed_demo_data.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.models.models import (
    User, DataAsset, GovernancePolicy,
    UserRole, AssetType, AssetStatus, SensitivityLevel, PolicySeverity,
)

engine = create_engine(settings.SYNC_DATABASE_URL)
Session = sessionmaker(bind=engine)


def seed():
    Base.metadata.create_all(engine)
    db = Session()

    print("Seeding users...")
    admin = User(
        email="admin@gap.internal",
        full_name="Platform Admin",
        hashed_password=hash_password("admin1234"),
        role=UserRole.ADMIN,
    )
    analyst = User(
        email="analyst@gap.internal",
        full_name="Data Analyst",
        hashed_password=hash_password("analyst1234"),
        role=UserRole.ANALYST,
    )
    auditor = User(
        email="auditor@gap.internal",
        full_name="Compliance Auditor",
        hashed_password=hash_password("auditor1234"),
        role=UserRole.AUDITOR,
    )
    db.add_all([admin, analyst, auditor])
    db.flush()

    print("Seeding governance policies...")
    policies = [
        GovernancePolicy(
            name="pii_metadata_completeness",
            description="All PII assets must have GDPR basis, steward, and description.",
            category="pii",
            severity=PolicySeverity.CRITICAL,
            rule_type="metadata_check",
            rule_definition={
                "required_fields": ["description", "steward_email"],
                "pii_must_have_basis": True,
            },
            applies_to_types=["table", "view", "file"],
            applies_to_domains=[],
            remediation_hint="Set gdpr_basis and assign steward_email.",
        ),
        GovernancePolicy(
            name="pii_column_sensitivity_tagging",
            description="PII columns must be labelled confidential or restricted.",
            category="pii",
            severity=PolicySeverity.HIGH,
            rule_type="column_check",
            rule_definition={
                "pii_columns_must_be_tagged": [
                    "email", "phone", "name", "surname", "dob",
                    "ssn", "iban", "address", "postcode", "ip_address",
                ],
            },
            applies_to_types=["table", "view"],
            applies_to_domains=[],
        ),
        GovernancePolicy(
            name="data_quality_baseline",
            description="Production assets must meet row_count and null-rate thresholds.",
            category="quality",
            severity=PolicySeverity.MEDIUM,
            rule_type="quality_check",
            rule_definition={
                "require_row_count_populated": True,
                "min_row_count": 0,
                "max_null_rate": 0.05,
            },
            applies_to_types=["table", "view"],
            applies_to_domains=["payments", "customers", "risk", "analytics"],
        ),
    ]
    db.add_all(policies)

    print("Seeding data assets...")
    assets = [
        DataAsset(
            name="payments.transactions",
            description="Core payments ledger. Records all payment events across all channels.",
            asset_type=AssetType.TABLE,
            source_system="payments_db",
            schema_name="payments",
            table_name="transactions",
            sensitivity=SensitivityLevel.RESTRICTED,
            domain="payments",
            steward_email="payments-team@example.com",
            contains_pii=True,
            gdpr_basis="contract",
            row_count=4820000,
            column_count=22,
            tags=["financial", "gdpr", "pii", "core"],
            metadata_json={
                "columns": [
                    {"name": "transaction_id", "sensitivity": "internal"},
                    {"name": "customer_id", "sensitivity": "confidential"},
                    {"name": "amount", "sensitivity": "confidential"},
                    {"name": "currency", "sensitivity": "internal"},
                    {"name": "iban", "sensitivity": "restricted"},
                    {"name": "card_number", "sensitivity": "restricted"},
                    {"name": "created_at", "sensitivity": "internal"},
                ],
                "null_rate": 0.001,
            },
        ),
        DataAsset(
            name="customers.profile",
            description="Customer master record. Full PII dataset.",
            asset_type=AssetType.TABLE,
            source_system="crm_db",
            schema_name="customers",
            table_name="profile",
            sensitivity=SensitivityLevel.CONFIDENTIAL,
            domain="customers",
            steward_email="data-governance@example.com",
            contains_pii=True,
            gdpr_basis="contract",
            row_count=250000,
            column_count=18,
            tags=["pii", "gdpr", "crm"],
            metadata_json={
                "columns": [
                    {"name": "customer_id", "sensitivity": "confidential"},
                    {"name": "full_name", "sensitivity": "confidential"},
                    {"name": "email_address", "sensitivity": "confidential"},
                    {"name": "phone_number", "sensitivity": "confidential"},
                    {"name": "date_of_birth", "sensitivity": "restricted"},
                    {"name": "address", "sensitivity": "confidential"},
                    {"name": "postcode", "sensitivity": "confidential"},
                    {"name": "created_at", "sensitivity": "internal"},
                ],
                "null_rate": 0.02,
            },
        ),
        DataAsset(
            name="risk.kyc_records",
            description="KYC verification records. Contains government-issued ID data.",
            asset_type=AssetType.TABLE,
            source_system="risk_db",
            schema_name="risk",
            table_name="kyc_records",
            sensitivity=SensitivityLevel.RESTRICTED,
            domain="risk",
            steward_email="compliance@example.com",
            contains_pii=True,
            gdpr_basis="legal_obligation",
            row_count=180000,
            column_count=14,
            tags=["pii", "gdpr", "kyc", "restricted"],
            metadata_json={
                "columns": [
                    {"name": "customer_id", "sensitivity": "confidential"},
                    {"name": "national_id", "sensitivity": "restricted"},
                    {"name": "passport_number", "sensitivity": "restricted"},
                    {"name": "verification_status", "sensitivity": "confidential"},
                ],
                "null_rate": 0.03,
            },
        ),
        DataAsset(
            name="analytics.monthly_revenue",
            description="Aggregated monthly revenue metrics. No PII.",
            asset_type=AssetType.VIEW,
            source_system="analytics_db",
            schema_name="analytics",
            table_name="monthly_revenue",
            sensitivity=SensitivityLevel.INTERNAL,
            domain="analytics",
            steward_email="analytics@example.com",
            contains_pii=False,
            row_count=360,
            column_count=8,
            tags=["analytics", "reporting", "finance"],
            metadata_json={"null_rate": 0.0},
        ),
        DataAsset(
            name="ops.audit_log",
            description=None,   # intentionally missing — will fail metadata check
            asset_type=AssetType.TABLE,
            source_system="ops_db",
            schema_name="ops",
            table_name="audit_log",
            sensitivity=SensitivityLevel.INTERNAL,
            domain="operations",
            steward_email=None,  # intentionally missing
            contains_pii=True,
            gdpr_basis=None,     # intentionally missing — critical violation
            row_count=None,
            column_count=10,
            tags=[],
            metadata_json={},
        ),
    ]
    db.add_all(assets)
    db.commit()
    db.close()

    print("\n✅ Seed complete.")
    print("   Admin login:   admin@gap.internal / admin1234")
    print("   Analyst login: analyst@gap.internal / analyst1234")
    print("   Auditor login: auditor@gap.internal / auditor1234")
    print("\n   API docs: http://localhost:8000/docs")


if __name__ == "__main__":
    seed()
