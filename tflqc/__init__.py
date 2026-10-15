"""tflqc - independent QC of descriptive TFL tables against listing data."""
from .recompute import recompute, STATS
from .compare import compare_table, Finding
from .report import write_findings

__version__ = "0.1.0"
