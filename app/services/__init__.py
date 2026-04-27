# backend/app/services/__init__.py

"""
Service layer — contains all business logic and external service integrations.

⚠️ IMPORTANT:
Do NOT import heavy modules here (like ChatService) to avoid circular imports.
Import services directly where needed.
"""

__all__ = []