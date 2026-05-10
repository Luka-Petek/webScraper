import requests
import json

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
MISTRAL = "mistral-nemo:12b"
MINI = "llama3" #hitrejsi
PREBUILT = "scraper-copilot"    #iz Modelfile-a zgrajen, dolocen kontekst, model, ...

def poslji_v_ollamo(sistemski_prompt, uporabniski_vnos):
    poln_prompt = f"{sistemski_prompt}\n\nUporabniški ukaz: {uporabniski_vnos}"
    
    payload = {
        "model": PREBUILT,
        "prompt": poln_prompt,
        "stream": True
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=500, stream=True)
        
        if response.status_code == 200:
            #vrstica po vrstici za streaming
            for line in response.iter_lines():
                if line:
                    decoded_line = line.decode('utf-8')
                    response_json = json.loads(decoded_line)
                    
                    chunk = response_json.get("response", "")
                    
                    yield chunk
        else:
            yield f"Napaka pri klicu Ollame (Status: {response.status_code}): {response.text}"
            
    except requests.exceptions.ConnectionError:
        yield f"⚠️ Povezava z Ollamo na naslovu {OLLAMA_URL} ni uspela! Preveri, če Ollama teče in če imaš naložen prebuilt model '{PREBUILT}'."
    except Exception as e:
        yield f"Prišlo je do nepričakovane napake: {str(e)}"