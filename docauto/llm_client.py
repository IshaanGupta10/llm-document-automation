"""Provider-agnostic LLM structured extraction.

Two clients share one interface: ``extract(text) -> dict``.
- MockLLMClient: deterministic rule-based stand-in so the pipeline, tests and
  evaluation run offline with no API key.
- OpenAICompatibleClient: talks to any OpenAI-compatible chat-completions
  endpoint (OpenAI, Azure OpenAI gateways, local servers, etc.) using only
  the standard library.
"""
import json
import os
import re
import urllib.request

FIELDS = ["supplier_name", "certificate_id", "jurisdiction", "exemption_type",
          "issue_date", "expiry_date", "verified"]

PROMPT = """Extract the following fields from the supplier certificate text below.
Return ONLY a JSON object with exactly these keys:
supplier_name, certificate_id, jurisdiction, exemption_type,
issue_date (YYYY-MM-DD), expiry_date (YYYY-MM-DD), verified (true/false).
Use null for any field that is not present. Do not invent values.

Certificate text:
---
{text}
---"""

class LLMError(Exception):
    pass

def _parse_json(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise LLMError(f"Model did not return valid JSON: {raw[:200]}") from e
    return {field: data.get(field) for field in FIELDS}

class MockLLMClient:
    """Rule-based extractor mimicking an LLM's structured JSON output."""
    PATTERNS = {
        "supplier_name": r"Supplier(?: Name)?:\s*(.+)",
        "certificate_id": r"Certificate (?:ID|Number|No\.?):\s*(\S+)",
        "jurisdiction": r"Jurisdiction:\s*(.+)",
        "exemption_type": r"Exemption Type:\s*(.+)",
        "issue_date": r"Issue Date:\s*(\d{4}-\d{2}-\d{2})",
        "expiry_date": r"(?:Expiry|Expiration) Date:\s*(\d{4}-\d{2}-\d{2})",
    }
    def extract(self, text):
        result = {}
        for field, pattern in self.PATTERNS.items():
            m = re.search(pattern, text, flags=re.IGNORECASE)
            result[field] = m.group(1).strip() if m else None
        m = re.search(r"Verified:\s*(yes|no|true|false)", text, flags=re.IGNORECASE)
        result["verified"] = m.group(1).lower() in {"yes", "true"} if m else None
        return result

class OpenAICompatibleClient:
    def __init__(self, api_key=None, base_url=None, model=None, timeout=60):
        self.api_key = api_key or os.environ.get("LLM_API_KEY")
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.model = model or os.environ.get("LLM_MODEL", "gpt-4o-mini")
        self.timeout = timeout
        if not self.api_key:
            raise LLMError("Set LLM_API_KEY (or use --provider mock)")
    def extract(self, text):
        payload = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": PROMPT.format(text=text)}],
            "temperature": 0,
        }).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=payload, method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read())
        except Exception as e:
            raise LLMError(f"LLM request failed: {e}") from e
        return _parse_json(body["choices"][0]["message"]["content"])

def make_client(provider):
    if provider == "mock":
        return MockLLMClient()
    if provider == "openai-compatible":
        return OpenAICompatibleClient()
    raise LLMError(f"Unknown provider: {provider}")
