import requests

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
MODEL_NAME = "mistral-nemo:12b"

def poslji_v_ollamo(sistemski_prompt, uporabniski_vnos):
    poln_prompt = f"{sistemski_prompt}\n\nUporabniški ukaz: {uporabniski_vnos}"
    
    payload = {
        "model": MODEL_NAME,
        "prompt": poln_prompt,
        "stream": False
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=500)
        if response.status_code == 200:
            return response.json().get("response", "Ni odgovora iz modela.")
        else:
            return f"Napaka pri klicu Ollame (Status: {response.status_code}): {response.text}"
    except requests.exceptions.ConnectionError:
        return f"⚠️ Povezava z Ollamo na naslovu {OLLAMA_URL} ni uspela! Preveri, če Ollama teče in če imaš naložen model '{MODEL_NAME}'."
    except Exception as e:
        return f"Prišlo je do nepričakovane napake: {str(e)}"