"""Asks a local model for the same sentence at four temperatures and counts how many different words come back."""
import json
import re
import urllib.request

URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"
PROMPT = "Write one short sentence that invites people to a tea shop in Pune."
TEMPERATURES = (0, 0.7, 1, 1.5)
RUNS = 5


def ask(temperature: float) -> str:
    body = {
        "model": MODEL,
        "stream": False,
        "messages": [{"role": "user", "content": PROMPT}],
        "options": {"temperature": temperature, "num_predict": 60},
    }
    request = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["message"]["content"].strip().replace("\n", " ")


for temperature in TEMPERATURES:
    answers = [ask(temperature) for _ in range(RUNS)]
    words = {word for answer in answers for word in re.findall(r"[a-z']+", answer.lower())}
    print(f"\ntemperature {temperature}: {len(set(answers))} different answers, {len(words)} different words")
    for answer in answers:
        print("  -", answer)

OPENAI_API_KEY = "sk-sZPWto9puZILFG8j2szZEN6GwpS5VfE9CRUMBvybhoACN3aW"
