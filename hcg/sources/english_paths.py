"""Names used by the English dataset and the pinned DAppSCAN checkout."""

ENGLISH_PROJECT = "SlowMist-Booster-Protocol_Smart_Contract_Security_Audit_Report"
# External path and projection identifier, fixed by the upstream dataset.
UPSTREAM_PROJECT = "SlowMist-Booster-Protocol_\u667a\u80fd\u5b89\u5168\u5ba1\u8ba1\u62a5\u544a"


def upstream_path(name):
    """Resolve the English project alias in paths and immutable projection keys."""
    return name.replace(ENGLISH_PROJECT, UPSTREAM_PROJECT)


def projection_keys(mapped):
    """Compare projected lines in the original audit's identifier namespace."""
    restored = {upstream_path(k): v for k, v in mapped.items()}
    if len(restored) != len(mapped):
        raise ValueError("Non-unique project alias in statement projection")
    return restored
