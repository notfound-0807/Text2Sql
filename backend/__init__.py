"""Backend package.

For Google Colab + Gemini, use GeminiSQLBot.
We also alias Gpt -> GeminiSQLBot for compatibility with the original repo.
"""

from .gemini_sqlbot import GeminiSQLBot

# Backwards-compatible alias
Gpt = GeminiSQLBot

__all__ = ["GeminiSQLBot", "Gpt"]
