import os
import requests

def resolve_model_name(api_key: str, requested_model: str) -> str:
    """
    Dynamically list available models from Google API and resolve the closest match
    based on keywords (flash, pro) and version strings (e.g. 3.5, 3.1, 2.5, 2.0, 1.5).
    """
    requested_lower = requested_model.lower().strip()
    
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            models_data = response.json().get("models", [])
            # Filter models that support generateContent method
            available_names = [m["name"] for m in models_data if "generateContent" in m.get("supportedGenerationMethods", [])]
            
            is_flash = "flash" in requested_lower
            is_pro = "pro" in requested_lower
            
            # Detect requested version (e.g. "3.5", "3.1")
            versions = ["3.5", "3.1", "2.5", "2.0", "1.5"]
            requested_version = None
            for v in versions:
                if v in requested_lower:
                    requested_version = v
                    break
            
            candidates = []
            for name in available_names:
                name_clean = name.replace("models/", "").lower()
                
                # Check keyword match
                keyword_match = False
                if is_flash and "flash" in name_clean:
                    keyword_match = True
                elif is_pro and "pro" in name_clean:
                    keyword_match = True
                
                if keyword_match:
                    # Check version match
                    version_match = False
                    if requested_version and requested_version in name_clean:
                        version_match = True
                    candidates.append((name, name_clean, version_match))
            
            if candidates:
                # 1. First priority: Both keyword and exact version version match
                for orig, clean, ver_match in candidates:
                    if ver_match:
                        resolved = orig.replace("models/", "")
                        print(f"[Gemini Resolver] Resolved '{requested_model}' -> '{resolved}' (exact version match)")
                        return resolved
                
                # 2. Second priority: Preferred fallback versions (like 1.5 or 2.5)
                for orig, clean, _ in candidates:
                    if is_flash and "1.5-flash" in clean:
                        resolved = orig.replace("models/", "")
                        print(f"[Gemini Resolver] Resolved '{requested_model}' -> '{resolved}' (matched stable 1.5-flash)")
                        return resolved
                    if is_pro and "1.5-pro" in clean:
                        resolved = orig.replace("models/", "")
                        print(f"[Gemini Resolver] Resolved '{requested_model}' -> '{resolved}' (matched stable 1.5-pro)")
                        return resolved
                
                # 3. Third priority: Just any keyword match
                resolved = candidates[0][0].replace("models/", "")
                print(f"[Gemini Resolver] Resolved '{requested_model}' -> '{resolved}' (fallback keyword match)")
                return resolved
    except Exception as e:
        print(f"[Gemini Resolver Warning] Failed to dynamically query ListModels: {e}. Using static mapping.")

    # Static fallback mapping
    if "flash" in requested_lower:
        if "3.5" in requested_lower:
            return "gemini-3.5-flash"
        return "gemini-1.5-flash"
    elif "pro" in requested_lower:
        if "3.1" in requested_lower:
            return "gemini-3.1-pro-preview"
        return "gemini-1.5-pro"
        
    return "gemini-1.5-flash"


def ask(system: str, user: str, model: str = "gemini-1.5-flash") -> str:
    """
    Call Google Gemini API using raw HTTP requests.
    Supports systemInstruction for high-fidelity prompting.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing required env var: GEMINI_API_KEY")
        
    api_key = api_key.strip()
    
    # Dynamically resolve model name via ListModels API
    resolved_model = resolve_model_name(api_key, model)
        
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
