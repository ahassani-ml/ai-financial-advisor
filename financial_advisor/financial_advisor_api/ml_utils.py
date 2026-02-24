import os
from groq import Groq


def get_groq_response(prompt):
    """
    Handles AI insights using Groq.
    No TensorFlow or heavy ML imports here to avoid DLL errors.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return "AI Insight unavailable (missing API key)."

    try:
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=300,
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)}"
