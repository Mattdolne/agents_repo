"""API pública de biblioteca do Agent Registry."""

from .resolver import ResolverError, discover, list_components, locate, resolve, validate_catalog

__all__ = ["ResolverError", "discover", "list_components", "locate", "resolve", "validate_catalog"]
