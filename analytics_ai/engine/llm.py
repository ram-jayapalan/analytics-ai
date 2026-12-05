"""LLM Client Abstraction with Mock Fallback.

Provides a unified interface using LiteLLM to interact with LLMs (Gemini, OpenAI, Anthropic, Ollama)
and includes an intelligent offline/mock mode for deterministic local testing and zero-cost execution.
"""

import logging
import os
from typing import Any

from pydantic import BaseModel

from analytics_ai.config import settings

logger = logging.getLogger(__name__)


class LLMResponse(BaseModel):
    """Standardized response from LLM."""

    content: str
    model: str
    is_mock: bool = False
    raw_response: dict[str, Any] | None = None


class LLMClient:
    """Unified LLM client using LiteLLM with fallback mock handling."""

    def __init__(self, model: str | None = None) -> None:
        # Default to Gemini 2.5 Flash or OpenAI mini
        self.model = model or os.getenv("LLM_MODEL", "gemini/gemini-2.5-flash")
        self._offline_mode = os.getenv("OFFLINE_MODE", "false").lower() in ("true", "1", "yes")

    def is_api_key_configured(self) -> bool:
        """Checks if appropriate API keys exist in the environment."""
        if self.model.startswith("gemini"):
            return bool(os.getenv("GEMINI_API_KEY") or settings.gemini_api_key)
        if self.model.startswith("gpt") or self.model.startswith("openai"):
            return bool(os.getenv("OPENAI_API_KEY") or settings.openai_api_key)
        # Ollama or local models do not require keys
        if self.model.startswith("ollama"):
            return True
        return bool(os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY"))

    def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        mock_response: str | None = None,
    ) -> LLMResponse:
        """Generates completion from LLM or returns mock response if offline / no key configured.

        Args:
            prompt: User prompt.
            system_prompt: Optional system instructions.
            temperature: Sampling temperature (0.0 for deterministic SQL generation).
            mock_response: Optional explicit mock response override for testing.

        Returns:
            LLMResponse object.
        """
        # If explicit mock or offline or no keys, use mock generator
        if mock_response is not None:
            return LLMResponse(content=mock_response, model=self.model, is_mock=True)

        if self._offline_mode or not self.is_api_key_configured():
            logger.info("Using mock LLM response (offline mode or no API key set).")
            return self._generate_mock_response(prompt, system_prompt)

        # Real LLM call via LiteLLM
        try:
            import litellm
            from litellm.types.utils import ModelResponse

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            resp = litellm.completion(
                model=self.model,
                messages=messages,
                temperature=temperature,
            )
            assert isinstance(resp, ModelResponse)
            content = resp.choices[0].message.content or ""
            return LLMResponse(
                content=content,
                model=self.model,
                is_mock=False,
                raw_response=resp.model_dump() if hasattr(resp, "model_dump") else None,
            )
        except Exception as e:
            logger.warning("LiteLLM call failed (%s); falling back to mock response.", e)
            return self._generate_mock_response(prompt, system_prompt)

    def _generate_mock_response(self, prompt: str, system_prompt: str | None) -> LLMResponse:
        """Deterministic mock response generator for standard analytics questions."""
        prompt_lower = prompt.lower()

        # Rule-based SQL generation for common queries
        if "revenue by category" in prompt_lower or ("category" in prompt_lower and "revenue" in prompt_lower):
            content = (
                "```sql\n"
                "SELECT \n"
                "    p.category, \n"
                "    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS net_revenue\n"
                "FROM order_items oi\n"
                "JOIN orders o ON oi.order_id = o.order_id\n"
                "JOIN products p ON oi.product_id = p.product_id\n"
                "WHERE o.status = 'completed'\n"
                "GROUP BY p.category\n"
                "ORDER BY net_revenue DESC;\n"
                "```\n"
                "**Reasoning**: Calculated net revenue grouped by product category for completed orders, joined via order_items and orders."
            )
        elif "top" in prompt_lower and ("customer" in prompt_lower or "buyer" in prompt_lower or "client" in prompt_lower):
            content = (
                "```sql\n"
                "SELECT \n"
                "    c.first_name, \n"
                "    c.last_name, \n"
                "    c.email, \n"
                "    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS net_revenue\n"
                "FROM customers c\n"
                "JOIN orders o ON c.customer_id = o.customer_id\n"
                "JOIN order_items oi ON o.order_id = oi.order_id\n"
                "WHERE o.status = 'completed'\n"
                "GROUP BY c.customer_id, c.first_name, c.last_name, c.email\n"
                "ORDER BY net_revenue DESC\n"
                "LIMIT 5;\n"
                "```\n"
                "**Reasoning**: Identified top 5 customers ranked by net revenue for completed orders."
            )
        elif "aov" in prompt_lower or "average order value" in prompt_lower:
            content = (
                "```sql\n"
                "SELECT \n"
                "    c.region, \n"
                "    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) / COUNT(DISTINCT o.order_id), 2) AS average_order_value\n"
                "FROM customers c\n"
                "JOIN orders o ON c.customer_id = o.customer_id\n"
                "JOIN order_items oi ON o.order_id = oi.order_id\n"
                "WHERE o.status = 'completed'\n"
                "GROUP BY c.region\n"
                "ORDER BY average_order_value DESC;\n"
                "```\n"
                "**Reasoning**: Calculated average order value (net revenue divided by distinct orders) grouped by customer region."
            )
        elif "order count" in prompt_lower or "orders by" in prompt_lower or "transactions" in prompt_lower:
            content = (
                "```sql\n"
                "SELECT \n"
                "    status, \n"
                "    COUNT(DISTINCT order_id) AS order_count\n"
                "FROM orders\n"
                "GROUP BY status\n"
                "ORDER BY order_count DESC;\n"
                "```\n"
                "**Reasoning**: Count of distinct orders grouped by order status."
            )
        else:
            # Generic fallback mock query
            content = (
                "```sql\n"
                "SELECT \n"
                "    COUNT(DISTINCT o.order_id) AS order_count, \n"
                "    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS net_revenue\n"
                "FROM orders o\n"
                "JOIN order_items oi ON o.order_id = oi.order_id\n"
                "WHERE o.status = 'completed';\n"
                "```\n"
                "**Reasoning**: Aggregate metrics across completed orders."
            )

        return LLMResponse(content=content, model=self.model, is_mock=True)
