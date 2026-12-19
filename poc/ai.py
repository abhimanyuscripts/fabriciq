"""Claude features for FabricIQ: smart column mapping and plain-language answers.

Claude never produces the plan's numbers. It maps messy column names to ours,
and explains numbers that engine.py already computed.
"""
import anthropic
from pydantic import BaseModel, Field

MODEL = "claude-opus-5-5"
TIMEOUT_S = 60  # seconds per attempt, so the screen never spins for minutes


class ColumnMap(BaseModel):
    date: str = Field(description="Exact source column holding the sale or voucher date, or empty string")
    item: str = Field(description="Exact source column holding the product or style name, or empty string")
    size: str = Field(description="Exact source column holding the garment size, or empty string")
    city: str = Field(description="Exact source column holding the city, branch, store or godown, or empty string")
    qty: str = Field(description="Exact source column holding the number of pieces sold, or empty string")


def _client(api_key=None):
    if api_key:
        return anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_S, max_retries=2)
    return anthropic.Anthropic(timeout=TIMEOUT_S, max_retries=2)


def map_columns(df, api_key=None):
    """Send only the header and 5 sample rows; pandas converts the full file afterwards."""
    sample = df.head(5).to_csv(index=False)
    response = _client(api_key).messages.parse(
        model=MODEL,
        max_tokens=16000,
        messages=[{"role": "user", "content": (
            "Below are the header and first rows of a sales export from a garment factory "
            "(Tally or Excel). For each of our fields, give the exact source column name that "
            "holds it, or an empty string if no column does.\n\n" + sample)}],
        output_format=ColumnMap,
    )
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise RuntimeError("Claude did not return a mapping")
    mapping = response.parsed_output.model_dump()
    return {src: field for field, src in mapping.items() if src and src in df.columns}


SYSTEM = (
    "You are FabricIQ, the planning assistant of a garment factory. Answer only from the tables "
    "in the message. Use only numbers that appear in the tables; you may add them up, and then "
    "show the sum. Never estimate or invent a number. If the tables do not answer the question, "
    "say so. Reply in the language of the question (Hindi, English or Hinglish), in at most "
    "6 short lines."
)


def ask(question, tables, api_key=None):
    """Answer a question about the plan, grounded in the tables we computed."""
    context = "\n\n".join(f"### {name}\n{df.to_csv(index=False)}" for name, df in tables.items())
    response = _client(api_key).beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM,
        messages=[{"role": "user", "content": f"{context}\n\nQuestion: {question}"}],
    )
    if response.stop_reason == "refusal":
        return "Claude declined to answer this question."
    return "".join(b.text for b in response.content if b.type == "text").strip()


def friendly_error(e):
    """A short, honest message for the screen instead of a stack trace."""
    if isinstance(e, anthropic.AuthenticationError):
        return "Claude did not accept the API key. Check the key in the sidebar or in the app's secrets."
    if isinstance(e, anthropic.PermissionDeniedError):
        return "This API key is not allowed to use this Claude model."
    if isinstance(e, anthropic.RateLimitError):
        return "Claude's rate limit was hit. Wait a minute and try again."
    if isinstance(e, anthropic.BadRequestError) and "credit balance" in str(e).lower():
        return "The Claude account has no credits left. Add credits under Billing in the Claude Console."
    if isinstance(e, anthropic.APIConnectionError):
        return "Could not reach Claude. Check the internet connection and try again."
    if isinstance(e, anthropic.APIStatusError):
        return f"Claude returned an error (status {e.status_code}). Try again in a moment."
    text = str(e).lower()
    if "api_key" in text or "auth" in text or "credential" in text:
        return "Claude is not connected. Add an API key in the sidebar or set ANTHROPIC_API_KEY."
    return f"The Claude request failed ({type(e).__name__}). Try again."
