import os
import requests

def resolve_model_name(requested_model: str) -> str:
    """
    Statically map model aliases to Google API IDs to prevent overhead.
    """
    requested_lower = requested_model.lower().strip()
    model_map = {
        "gemini 3.5 flash": "gemini-3.5-flash",
        "gemini-3.5-flash": "gemini-3.5-flash",
        "3.5 flash": "gemini-3.5-flash",
        
        "gemini 3.1 pro": "gemini-3.1-pro-preview",
        "gemini-3.1-pro-preview": "gemini-3.1-pro-preview",
        "3.1 pro": "gemini-3.1-pro-preview",
        
        "gemini 2.5 flash": "gemini-2.5-flash",
        "gemini 2.5 pro": "gemini-2.5-pro",
        "gemini 2.0 flash": "gemini-2.0-flash",
        
        "gemini 1.5 flash": "gemini-1.5-flash",
        "gemini 1.5 pro": "gemini-1.5-pro",
    }
    resolved = model_map.get(requested_lower, requested_model)
    print(f"[Gemini Resolver] Mapped '{requested_model}' -> '{resolved}'")
    return resolved


def ask(system: str, user: str, model: str = "gemini-1.5-flash") -> str:
    """
    Call Google Gemini API using raw HTTP requests.
    Supports systemInstruction for high-fidelity prompting.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing required env var: GEMINI_API_KEY")
        
    api_key = api_key.strip()
    
    # Statically resolve model name
    resolved_model = resolve_model_name(model)
        
    headers = {
        "Content-Type": "application/json"
    }
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{resolved_model}:generateContent?key={api_key}"
    
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": user}
                ]
            }
        ],
        "systemInstruction": {
            "parts": [
                {"text": system}
            ]
        },
        "generationConfig": {
            "temperature": 0.0
        }
    }
    
    response = requests.post(url, json=payload, headers=headers, timeout=120)
    if response.status_code != 200:
        raise RuntimeError(f"Gemini API Error {response.status_code}: {response.text}")
        
    res_json = response.json()
    
    try:
        text = res_json["candidates"][0]["content"]["parts"][0]["text"]
        return text.strip()
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Failed to parse Gemini API response: {e}. Raw response: {res_json}")
