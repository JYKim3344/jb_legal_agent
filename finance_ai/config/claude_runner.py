from __future__ import annotations

import os
import requests
import subprocess

from finance_ai.config import gemini_runner


def ask(system: str, user: str, model_type: str = "clarifier") -> str:
    # 1. Use Gemini if specified
    use_gemini = os.environ.get("USE_GEMINI_LLM", "false").lower() in ("true", "1", "yes")
    
    if use_gemini:
        if model_type == "attorney":
            model = os.environ.get("GEMINI_ATTORNEY_MODEL", "gemini-1.5-pro")
        else:
            model = os.environ.get("GEMINI_CLARIFIER_MODEL", "gemini-1.5-flash")
            
        try:
            return gemini_runner.ask(system, user, model=model)
        except Exception as e:
            print(f"[Gemini Error] {e}. Falling back to default runner...")

    # 2. Use local LLM if specified
    use_local = os.environ.get("USE_LOCAL_LLM", "false").lower() in ("true", "1", "yes")
    
    if use_local:
        model = os.environ.get("LOCAL_LLM_MODEL", "qwen2.5:14b-instruct-q4_K_M")
        ollama_host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        
        try:
            url = f"{ollama_host}/api/chat"
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user}
                ],
                "stream": False,
                "options": {
                    "temperature": 0.0,
                    "num_predict": 2048
                }
            }
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            res_json = response.json()
            return res_json["message"]["content"].strip()
        except Exception as e:
            # Fall back to claude CLI if Ollama is not ready yet
            print(f"[Ollama Error] {e}. Falling back to claude CLI...")

    # 3. Default: Claude CLI
    prompt = f"<system>\n{system}\n</system>\n\n{user}"
    result = subprocess.run(
        ["claude", "-p", "--tools", "", "--permission-mode", "dontAsk", "--output-format", "text"],
        input=prompt,
        capture_output=True,
        text=True,
        env=os.environ,
        timeout=180,
    )
    if result.returncode != 0:
        raise RuntimeError(f"claude CLI error: {result.stderr.strip()}")
    return result.stdout.strip()
