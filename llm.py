import os
import time
from openai import OpenAI, RateLimitError, APITimeoutError, APIConnectionError, APIStatusError
from dotenv import load_dotenv

load_dotenv(override=True)

class LLMError(Exception):
    pass

def ask_llm(prompt, attempts=3):
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")
    if not api_key or not model:
        raise LLMError("GROQ_API_KEY or GROQ_MODEL is missing")
    client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key,
                    timeout=15, max_retries=0)
    last = None
    for attempt in range(attempts):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            return response.choices[0].message.content
        except (RateLimitError, APITimeoutError, APIConnectionError) as e:
            last = e
        except APIStatusError as e:
            if e.status_code < 500:
                raise LLMError(str(e))
            last = e
        except Exception as e:
            raise LLMError(str(e))
        print(f"LLM retry {attempt + 1}/{attempts}: {last}")
        time.sleep(2 ** attempt)   # 1s, 2s, 4s
    raise LLMError(f"LLM failed after {attempts} attempts: {last}")