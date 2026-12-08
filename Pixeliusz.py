import itertools
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

MODEL = "llama3.2"  # Zmień na nazwę modelu, który masz w Ollama
OLLAMA_URL = "http://localhost:11434/api/chat"

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


def animate(stop_event, message):
    frames = itertools.cycle(["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧"])
    while not stop_event.is_set():
        sys.stdout.write(f"\r{next(frames)} {message}   ")
        sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write("\r" + " " * (len(message) + 8) + "\r")
    sys.stdout.flush()


def ask_ollama(messages):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False
    }).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result["message"]["content"].strip()


def speak(text):
    if pyttsx3 is None:
        print("(TTS wyłączony: zainstaluj pakiet pyttsx3)")
        return

    stop_event = threading.Event()
    animation = threading.Thread(
        target=animate, args=(stop_event, "Bot mówi"), daemon=True
    )
    animation.start()

    try:
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception as error:
        print(f"\nNie udało się uruchomić TTS: {error}")
    finally:
        stop_event.set()
        animation.join()


def main():
    print("Lokalny bot koła naukowego")
    print("Wpisz /koniec, aby zakończyć.\n")

    messages = [{
        "role": "system",
        "content": (
            "Jesteś pomocnym, zwięzłym asystentem koła naukowego. "
            "Odpowiadaj po polsku."
        )
    }]

    while True:
        try:
            question = input("Ty: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nDo zobaczenia!")
            break

        if not question:
            continue
        if question.lower() in {"/koniec", "/exit", "quit"}:
            print("Do zobaczenia!")
            break

        messages.append({"role": "user", "content": question})
        stop_event = threading.Event()
        animation = threading.Thread(
            target=animate, args=(stop_event, "Bot myśli"), daemon=True
        )
        animation.start()

        try:
            answer = ask_ollama(messages)
        except urllib.error.URLError:
            answer = None
            print("\nNie mogę połączyć się z Ollama. Uruchom Ollama i sprawdź,")
            print(f"czy model '{MODEL}' jest zainstalowany.")
        except Exception as error:
            answer = None
            print(f"\nBłąd: {error}")
        finally:
            stop_event.set()
            animation.join()

        if answer:
            print(f"Bot: {answer}\n")
            messages.append({"role": "assistant", "content": answer})
            speak(answer)

        # Ogranicz historię, żeby nie rosła bez końca.
        if len(messages) > 21:
            messages = [messages[0]] + messages[-20:]


if __name__ == "__main__":
    main()
