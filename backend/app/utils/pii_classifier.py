"""
PII Classification Utility
===========================
Classifies data asset columns for PII presence using keyword matching and
pattern-based heuristics. In production this can be backed by a
regex/ML model or a tool like Presidio.
"""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# High-confidence PII column name keywords
PII_KEYWORDS: Dict[str, str] = {
    # Identity
    "full_name": "name",   "first_name": "name",  "last_name": "name",
    "surname": "name",     "forename": "name",
    # Contact
    "email": "email",      "email_address": "email",
    "phone": "phone",      "phone_number": "phone", "mobile": "phone", "tel": "phone",
    # Financial
    "iban": "financial",   "account_number": "financial",
    "card_number": "financial", "pan": "financial", "sort_code": "financial",
    "credit_card": "financial",
    # Identity numbers
    "ssn": "govt_id",      "national_id": "govt_id", "passport": "govt_id",
    "tax_id": "govt_id",   "nin": "govt_id",
    # Location
    "address": "location", "postcode": "location", "zip_code": "location",
    "street": "location",  "city": "location",
    # Biometric / health
    "date_of_birth": "dob", "dob": "dob", "birth_date": "dob", "age": "dob",
    "ip_address": "network", "ip": "network",
    "user_id": "identifier", "customer_id": "identifier",
}

# Regex patterns for detecting PII values in sample data
PII_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),
    "phone": re.compile(r"\b(\+?\d[\d\s\-().]{7,15}\d)\b"),
    "uk_postcode": re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.I),
    "iban": re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{4,30}\b"),
    "ip_address": re.compile(r"\b\d{1,3}(\.\d{1,3}){3}\b"),
}


@dataclass
class ColumnClassification:
    column_name: str
    is_pii: bool
    pii_category: Optional[str]
    confidence: float              # 0.0 – 1.0
    detection_method: str          # "keyword" | "pattern" | "none"
    recommended_sensitivity: str   # "confidential" | "restricted" | "internal"


@dataclass
class AssetClassificationResult:
    asset_name: str
    columns_checked: int
    pii_columns: List[ColumnClassification] = field(default_factory=list)
    non_pii_columns: List[ColumnClassification] = field(default_factory=list)
    recommended_asset_sensitivity: str = "internal"
    contains_pii: bool = False

    @property
    def pii_column_names(self) -> List[str]:
        return [c.column_name for c in self.pii_columns]


class PIIClassifier:
    """
    Classifies individual columns and full asset schemas for PII presence.
    """

    def classify_column(self, column_name: str, sample_values: Optional[List[str]] = None) -> ColumnClassification:
        normalised = column_name.lower().strip()

        # Keyword check
        for keyword, category in PII_KEYWORDS.items():
            if keyword in normalised or normalised in keyword:
                sensitivity = "restricted" if category in ("govt_id", "financial", "dob") else "confidential"
                return ColumnClassification(
                    column_name=column_name,
                    is_pii=True,
                    pii_category=category,
                    confidence=0.95,
                    detection_method="keyword",
                    recommended_sensitivity=sensitivity,
                )

        # Pattern check on sample values
        if sample_values:
            for val in sample_values[:20]:
                if not isinstance(val, str):
                    continue
                for pattern_name, pattern in PII_PATTERNS.items():
                    if pattern.search(val):
                        return ColumnClassification(
                            column_name=column_name,
                            is_pii=True,
                            pii_category=pattern_name,
                            confidence=0.75,
                            detection_method="pattern",
                            recommended_sensitivity="confidential",
                        )

        return ColumnClassification(
            column_name=column_name,
            is_pii=False,
            pii_category=None,
            confidence=0.90,
            detection_method="none",
            recommended_sensitivity="internal",
        )

    def classify_asset(
        self,
        asset_name: str,
        columns: List[Dict],
    ) -> AssetClassificationResult:
        """
        columns: list of {"name": str, "sample_values": [...] (optional)}
        """
        result = AssetClassificationResult(
            asset_name=asset_name,
            columns_checked=len(columns),
        )

        has_restricted = False
        for col in columns:
            classification = self.classify_column(
                col["name"],
                col.get("sample_values"),
            )
            if classification.is_pii:
                result.pii_columns.append(classification)
                if classification.recommended_sensitivity == "restricted":
                    has_restricted = True
            else:
                result.non_pii_columns.append(classification)

        result.contains_pii = len(result.pii_columns) > 0
        if result.contains_pii:
            result.recommended_asset_sensitivity = "restricted" if has_restricted else "confidential"

        return result


# Module-level singleton
classifier = PIIClassifier()
