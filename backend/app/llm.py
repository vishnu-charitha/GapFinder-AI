import json
import re
import os
from typing import List, Dict, Any, Optional
import requests
from app.config import settings

class AIError(Exception):
    """Custom exception for LLM provider errors."""
    def __init__(self, message: str, status_code: int = 500, error_type: str = "ai_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type

def clean_json_output(raw_text: str) -> str:
    """Extracts valid JSON from markdown code fences or strings."""
    raw_text = raw_text.strip()
    match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_text)
    if match:
        return match.group(1).strip()
    return raw_text

def call_gemini(prompt: str, system_instruction: str = "") -> str:
    """
    Calls Google Gemini API using google-generativeai SDK with robust fallback to REST v1beta.
    Handles rate limits, invalid keys, model availability, and network failures.
    """
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key:
        raise AIError(
            message="Google Gemini API key is missing. Set GEMINI_API_KEY in backend/.env to enable live AI.",
            status_code=401,
            error_type="missing_api_key"
        )

    model_name = settings.GEMINI_MODEL or "gemini-1.5-flash"
    
    # Method 1: Use google-generativeai SDK
    try:
        import google.generativeai as genai
        from google.api_core.exceptions import GoogleAPICallError, ResourceExhausted, PermissionDenied, InvalidArgument
        
        genai.configure(api_key=api_key)
        
        generation_config = {
            "temperature": 0.2,
            "top_p": 0.95,
            "top_k": 40,
            "max_output_tokens": 2048,
        }
        
        model = genai.GenerativeModel(
            model_name=model_name,
            generation_config=generation_config,
            system_instruction=system_instruction if system_instruction else None
        )
        
        response = model.generate_content(prompt)
        if response and response.text:
            return response.text
    except ResourceExhausted as e:
        raise AIError("Google Gemini API rate limit exceeded. Please wait a moment and try again.", 429, "rate_limit")
    except PermissionDenied as e:
        raise AIError("Invalid Google Gemini API key. Please verify your GEMINI_API_KEY in backend/.env.", 403, "invalid_api_key")
    except InvalidArgument as e:
        raise AIError(f"Gemini API invalid request: {str(e)}", 400, "invalid_argument")
    except Exception as sdk_err:
        # Fallback to direct HTTPS REST API if SDK call encountered compatibility or parsing issue
        pass

    # Method 2: Direct REST API (guarantees connectivity across environments)
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        
        parts = []
        if system_instruction:
            parts.append({"text": f"System Directive:\n{system_instruction}\n\n"})
        parts.append({"text": prompt})
        
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 2048
            }
        }
        
        res = requests.post(url, json=payload, timeout=40)
        
        if res.status_code == 200:
            data = res.json()
            candidates = data.get("candidates", [])
            if candidates:
                content = candidates[0].get("content", {})
                parts = content.get("parts", [])
                if parts and "text" in parts[0]:
                    return parts[0]["text"]
            raise AIError("Gemini returned an empty response.", 502, "empty_response")
        elif res.status_code == 400:
            err_msg = res.json().get("error", {}).get("message", "Bad request.")
            raise AIError(f"Gemini API error (400): {err_msg}", 400, "invalid_request")
        elif res.status_code in (401, 403):
            raise AIError("Authentication failed: Invalid or expired Google Gemini API key.", 403, "invalid_api_key")
        elif res.status_code == 429:
            raise AIError("Google Gemini API rate limit reached. Please retry in a few seconds.", 429, "rate_limit")
        else:
            raise AIError(f"Gemini API error ({res.status_code}): {res.text[:200]}", res.status_code, "api_failure")
            
    except requests.exceptions.Timeout:
        raise AIError("Gemini API request timed out after 40 seconds.", 504, "timeout")
    except requests.exceptions.ConnectionError:
        raise AIError("Network connection failure when connecting to Gemini API.", 503, "network_error")

def call_openrouter(prompt: str, system_instruction: str = "") -> str:
    """
    Calls OpenRouter API if configured.
    """
    api_key = settings.OPENROUTER_API_KEY.strip()
    if not api_key:
        raise AIError("OpenRouter API key is missing. Set OPENROUTER_API_KEY in backend/.env.", 401, "missing_api_key")
        
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    messages = []
    if system_instruction:
        messages.append({"role": "system", "content": system_instruction})
    messages.append({"role": "user", "content": prompt})
    
    payload = {
        "model": "google/gemini-2.0-flash-exp:free",
        "messages": messages,
        "temperature": 0.2
    }
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=40)
        if res.status_code == 200:
            data = res.json()
            return data["choices"][0]["message"]["content"]
        raise AIError(f"OpenRouter API error ({res.status_code}): {res.text[:200]}", res.status_code, "api_failure")
    except requests.exceptions.RequestException as e:
        raise AIError(f"OpenRouter network error: {str(e)}", 503, "network_error")

def call_llm(prompt: str, system_instruction: str = "", provider: Optional[str] = None) -> Dict[str, Any]:
    """
    Routes to the configured LLM provider (Google Gemini default).
    Returns a dict with:
      - text: raw response text
      - provider: 'gemini' | 'openrouter' | 'deterministic'
      - is_live: True if real AI generated the response
    """
    provider = provider or settings.DEFAULT_LLM_PROVIDER
    
    # Priority 1: Gemini Live
    if settings.GEMINI_API_KEY.strip():
        output = call_gemini(prompt, system_instruction)
        return {"text": output, "provider": "gemini", "is_live": True}
        
    # Priority 2: OpenRouter Live
    elif settings.OPENROUTER_API_KEY.strip():
        output = call_openrouter(prompt, system_instruction)
        return {"text": output, "provider": "openrouter", "is_live": True}
        
    # No keys present: explicitly signal missing key
    else:
        raise AIError(
            message="No API Key configured. Add GEMINI_API_KEY to backend/.env to activate live Google Gemini inference.",
            status_code=401,
            error_type="missing_api_key"
        )
