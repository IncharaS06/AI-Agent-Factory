def estimate_tokens(text: str) -> int:
    """Estimate token count for local/Ollama-style observability.

    This intentionally avoids external tokenizer dependencies. It is approximate,
    but stable and good enough for local cost ceilings until model-native usage is
    available.
    """
    if not text:
        return 0
    return max(1, len(text) // 4)


def estimate_message_tokens(messages: list[dict]) -> int:
    total = 0
    for message in messages:
        total += estimate_tokens(str(message.get("role", "")))
        total += estimate_tokens(str(message.get("content", "")))
    return total
