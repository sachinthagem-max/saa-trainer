# SAA-C03 study hub

A study site for the AWS Certified Solutions Architect – Associate exam (SAA-C03). It has spaced-repetition memory palaces, an 80/20 answer-elimination guide, timed mock exams, a mistake deck, daily streaks and domain readiness.

- **Home:** [index.html](index.html). Shows your streak, today's goal, a 26-week activity calendar, decks, exam readiness and the booking gate.
- **Memory palace, complete:** [palace.html](palace.html). 580 cards in 17 rooms, with contrast drills and mechanisms.
- **80/20 guide:** [guide.html](guide.html). Four-pass method, kill list, decoys, trigger map, numbers and the strike-out drill.
- **Mapping sheet:** [mapping.html](mapping.html). Maps phrases in a question to the service to pick, focused on cost-optimisation questions.
- **Focus decks:** [resilient.html](resilient.html) has 65 cards and [high-performing.html](high-performing.html) has 88.
- **Exam mode:** [exam.html](exam.html). It needs a question bank that isn't in this repo (see below). It offers:
  - 65-question mocks weighted like the exam (Secure 20, Resilient 17, High-performing 15, Cost 13), with a 130-minute clock and flags
  - Quick 10s, by domain or mixed
  - a mistake deck: a question leaves after 3 right answers in a row

Progress is saved in your browser (localStorage). To move it between devices, use **Export progress** and **Import progress** at the bottom of Home. Importing merges with what is already there, so nothing is lost. The same code also runs as a Claude artifact, where progress syncs to your account.

## Question bank

Exam mode reads `questions.json`, which lives next to `exam.html`. It isn't included here because the questions come from paid practice tests. The file is a JSON array of objects like this:

```json
{"id":"T1Q5","d":"SEC","s":"Question stem","o":["Option A","Option B","Option C","Option D"],"a":[1],"x":"Explanation"}
```

- `d` is the domain: SEC, RES, HP or COST.
- `a` holds the indices of the correct options. It has more than one index for "choose two" questions.

The file is git-ignored, so it never gets pushed.

The scaled score in exam mode is only an estimate (100 + 900 × share right, against the 720 pass mark).

`tests/` has Playwright checks. Exam tests need a local `questions.json`. Serve the folder with `python -m http.server 8765` and run them with Python.
