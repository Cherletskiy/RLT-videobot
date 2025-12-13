import sys
import time

import requests


def wait_for_ollama(url, max_retries=30, delay=2):
    for i in range(max_retries):
        try:
            resp = requests.get(url)
            if resp.status_code == 200:
                print("Ollama API доступен")
                return True
        except requests.exceptions.RequestException:
            pass
        print(f"Ожидание Ollama... ({i+1}/{max_retries})")
        time.sleep(delay)
    print("Ollama API недоступен")
    return False


def pull_model(model_name):
    print(f"Загрузка модели {model_name}...")
    resp = requests.post(
        "http://ollama:11434/api/pull", json={"name": model_name}, stream=True
    )
    for line in resp.iter_lines():
        if line:
            print(".", end="", flush=True)  # прогресс
    print("\nМодель загружена")


if __name__ == "__main__":
    if not wait_for_ollama("http://ollama:11434"):
        sys.exit(1)
    pull_model("llama3.1:8b")
