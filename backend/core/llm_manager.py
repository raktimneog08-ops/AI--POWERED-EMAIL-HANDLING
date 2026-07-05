import os
import re
import time
import google.generativeai as genai

def get_all_api_keys(api_key_override=None):
    """Returns a list of API keys to try in order."""
    if api_key_override:
        return [api_key_override]
    
    keys = []
    # Check for GEMINI_API_KEY, GEMINI_API_KEY_1, GEMINI_API_KEY_2, etc.
    base_key = os.getenv("GEMINI_API_KEY")
    if base_key:
        # Support comma separated keys in the base env var
        for k in base_key.split(","):
            k = k.strip()
            if k and k not in keys:
                keys.append(k)
                
    # Also check GEMINI_API_KEY_1, GEMINI_API_KEY_2, etc.
    for i in range(1, 10):
        k = os.getenv(f"GEMINI_API_KEY_{i}")
        if k:
            for sub_k in k.split(","):
                sub_k = sub_k.strip()
                if sub_k and sub_k not in keys:
                    keys.append(sub_k)
                    
    if not keys:
        raise EnvironmentError("GEMINI_API_KEY not found. Please add it to your .env file.")
        
    return keys

def generate_content_with_retry(prompt, model_names, generation_config=None, api_key_override=None, status_callback=None):
    """
    Executes a Gemini prompt with built-in retries, model fallbacks, and API key rotation.
    Returns (response_text, successful_model_name, successful_api_key) or raises exception.
    """
    api_keys = get_all_api_keys(api_key_override)
    last_exception = None
    
    for api_key in api_keys:
        genai.configure(api_key=api_key)
        
        for model_name in model_names:
            if not model_name:
                continue
                
            model = genai.GenerativeModel(model_name)
            max_retries = 3
            
            for attempt in range(max_retries):
                try:
                    kwargs = {}
                    if generation_config:
                        kwargs["generation_config"] = generation_config
                        
                    response = model.generate_content(prompt, **kwargs)
                    return response.text.strip(), model_name, api_key
                except Exception as e:
                    last_exception = e
                    error_str = str(e).lower()
                    
                    if "429" in error_str or "quota" in error_str or "rate limit" in error_str or "limit: 0" in error_str:
                        if "perday" in error_str or "daily" in error_str or "per_day" in error_str or "limit: 0" in error_str:
                            msg = f"Daily quota or access limit hit for {model_name} on current API key. Skipping to next fallback."
                            print(msg)
                            if status_callback:
                                status_callback(msg)
                            break # Break retry loop, go to next model or key
                        
                        # Minute-based rate limit
                        if attempt < max_retries - 1:
                            match = re.search(r'retry in ([\d\.]+)s', str(e), re.IGNORECASE)
                            if not match:
                                match = re.search(r'seconds:\s*(\d+)', str(e), re.IGNORECASE)
                            delay = float(match.group(1)) + 2.0 if match else (2 ** attempt * 5)
                            msg = f"Rate limit hit for {model_name}. Waiting {delay}s before retrying..."
                            print(msg)
                            if status_callback:
                                status_callback(msg)
                            time.sleep(delay)
                            continue
                            
                    # Break out of retries for non-rate-limit errors
                    break
                    
    # If we exhaust all keys, models, and retries
    if last_exception and "quota" in str(last_exception).lower() or "limit: 0" in str(last_exception).lower() or "429" in str(last_exception):
        raise Exception(f"QUOTA_EXHAUSTED: All configured API keys and models have reached their usage limits.")
    raise Exception(f"Failed to generate content after exhausting keys and models. Last error: {str(last_exception)}")
