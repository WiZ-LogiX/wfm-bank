"""Deterministic source discovery and WFM knowledge ingestion."""

from .pipeline import IngestionPipeline, run_ingestion

__all__ = ["IngestionPipeline", "run_ingestion"]
