"""AI assistant. Receives only the logged-in institute's rows, without names or roll numbers."""
import os, re

import streamlit as st


def _setting(key, default=None):
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key, default)


def ask(df, history):
    key = _setting("GEMINI_API_KEY")
    if not key:
        return "AI assistant chalu karne ke liye GEMINI_API_KEY set karein."
    from google import genai
    from google.genai import types

    data = df.sort_values("current_score").head(300).drop(columns=["name", "roll_no", "batch"])
    data["id"] = "S" + data["id"].astype(str)
    system = (
        "You are an academic assistant for a coaching institute. Reply in the user's language. "
        "Answer only from the data below and say when it is not enough. Refer to students by id (e.g. S12).\n"
        f"Total students: {len(df)} (rows below: the {len(data)} lowest scorers)\n"
        f"Summary of all:\n{df.drop(columns='id').describe().round(1).to_csv()}\n"
        f"Rows:\n{data.to_csv(index=False)}"
    )
    contents = [
        {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
        for m in history[-9:]
    ]
    try:
        with genai.Client(api_key=key, http_options=types.HttpOptions(timeout=60_000)) as client:
            reply = client.models.generate_content(
                model=_setting("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=system),
            )
    except Exception as e:
        detail = str(e).replace(key, "***")[:400]
        return f"Gemini se jawab nahi mila.\n\nError: `{type(e).__name__}: {detail}`"
    text = reply.text or "Gemini ne khali jawab diya. Sawal dobara likh kar try karein."
    names = {f"S{i}": f"{n} ({r})" for i, n, r in zip(df.id, df["name"], df.roll_no)}
    return re.sub(r"\bS\d+\b", lambda m: names.get(m[0], m[0]), text)
