# Four temperatures, one tea shop

## What I built

A small script that asks a local model for the same sentence at temperature 0, 0.7, 1 and 1.5, ten times each. Only the temperature changes. It counts how many different answers and different words come back.

## How to run

1. Install Ollama and run `ollama pull llama3.2:3b`.
2. Run `python temperature_runs.py`. It needs no API key and no extra packages.

## Result

| Temperature | Different answers (of 10) | Different words |
|---|---|---|
| 0 | 1 | 16 |
| 0.7 | 10 | 59 |
| 1 | 10 | 79 |
| 1.5 | 10 | 93 |

One answer from each run:

- 0: "Step into our cozy tea shop in Pune, where warm conversations and soothing brews await you." (all ten were the same)
- 0.7: "Join us at our charming tea shop in Pune, where warm conversations and soothing blends await you."
- 1: "Escape to the charming streets of Pune and indulge in a delightful cup of tea at our cozy tea shop, where traditional Indian flavors meet modern comforts."
- 1.5: "Step into the serene world of our Pune tea shop, where tradition meets modernity and every sip is a taste of bliss."

I did not see broken or strange words, even at 1.5. This model stays readable there for such a short sentence.

My choices:

- Phone numbers from emails: 0, because the answer must be the same every time, and at 0 all ten were.
- Shoe shop chatbot: 0.7, because the wording changes a little but the meaning stays the same.
- Birthday rhymes: 1, because it gives many different words and still reads well. 1.5 gave even more, but I do not need that much for a rhyme.
