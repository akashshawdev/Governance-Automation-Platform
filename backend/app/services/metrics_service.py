"""
Metrics Service
===============
Provides a Prometheus-compatible text format metrics endpoint.
In production, replace with prometheus_client library.
"""


async def get_metrics_text() -> dict:
    """
    Returns basic application metrics in a structured format.
    For full Prometheus integration, use the prometheus_client library
    and expose a /metrics endpoint with the standard text format.
    """
    return {
        "gap_info": {
            "description": "Governance Automation Platform operational metrics",
            "metrics": [
                "gap_assets_total",
                "gap_assets_scanned_total",
                "gap_compliance_rate",
                "gap_critical_violations_total",
                "gap_jobs_success_total",
                "gap_jobs_failed_total",
            ],
        }
    }
