# LearnMate AI - SDG 4 Study Support Chatbot

**Student capstone prototype for Lenovo LEAP | Milestone 8: Capstone Project**

LearnMate AI is an offline-first study-support chatbot for foundational computing and AI topics. A learner asks a question, chooses a topic and explanation level, and receives the closest relevant answer from a small curated knowledge base. A short quiz mode provides practice and feedback.

## Why this project?

The project is aligned with **UN Sustainable Development Goal 4 (Quality Education)**. It is a modest supplementary learning tool, not a replacement for teachers, schools, textbooks or reliable internet access. It is designed to make selected course explanations easier to revisit.

## Features

- NLP-based question matching using TF-IDF weighting and cosine similarity.
- Topic filtering across AI, machine learning, deep learning, NLP, Python, prompt engineering, and AI agents/chatbots.
- Simple and detailed explanation modes.
- Short multiple-choice quizzes with explanatory feedback.
- An explicit fallback when the knowledge base does not contain a confident match.
- Local-only prototype; no API key, account, external AI service or student profile is required.

## Requirements

- Python 3.9 or newer.
- No third-party Python packages are required. The application uses the Python standard library.

## Run locally

1. Extract the project folder.
2. Open a terminal inside the extracted `Lenovo_LEAP_Capstone_LearnMate` folder.
3. Run:

   ```bash
   python run.py
   ```

4. Open `http://127.0.0.1:8000` in a browser.
5. Try one of these questions:
   - What is machine learning?
   - Explain tokenization in NLP.
   - How do I define a function in Python?
   - What is an AI agent?
6. Select **Start a quiz** to test the quiz flow.
7. Press `Ctrl+C` in the terminal to stop the server.

## Project structure

```text
Lenovo_LEAP_Capstone_LearnMate/
├── app/
│   ├── server.py              # HTTP server and TF-IDF retrieval logic
│   ├── index.html             # Browser interface
│   ├── styles.css             # Responsive design
│   └── app.js                 # Chat and quiz interactions
├── data/
│   ├── knowledge_base.json    # Curated study notes
│   └── quiz_bank.json         # Multiple-choice questions
├── tests/
│   └── test_app.py            # Retrieval and HTTP API tests
├── docs/                      # Capstone diagrams and supporting material
├── screenshots/               # Genuine local-demo screenshots
├── run.py                     # Application entry point
├── requirements.txt
├── LICENSE
└── README.md
```

## How the NLP retrieval works

1. The application tokenizes each knowledge-base entry and the learner's question.
2. It builds term-frequency / inverse-document-frequency (TF-IDF) vectors.
3. It compares the question vector with each eligible knowledge entry using cosine similarity.
4. It returns the highest-scoring entry only when it passes the configured minimum score; otherwise it shows a fallback message.
5. The learner can request a simple or detailed explanation.

This is **retrieval-based NLP**, not a large language model. It does not generate arbitrary new facts. The quiz feedback is also based on predefined questions and explanations.

## Run tests

From the project folder:

```bash
python -m unittest discover -s tests -v
```

The tests check question retrieval, detail mode, fallback behaviour, topic filtering, the `/api/ask` endpoint, input validation and quiz answer checking.

## Limitations and responsible use

- The knowledge base is intentionally small and covers introductory topics only.
- Matching quality depends on the wording of the question and the quality of the curated notes.
- The prototype does not authenticate users, save progress, or provide teacher analytics.
- It has not been evaluated with a real student cohort; do not claim learning gains or measured accuracy.
- It is a support tool, not an authority for grades, examinations, medical/legal advice or other high-stakes decisions.
- The local demo server is intended for localhost demonstration, not public production deployment.
- No student personal data is needed. Do not add names, phone numbers or sensitive records to the knowledge base.

## GitHub publication

The complete project package, including source code, screenshots, tests, the editable report and the named PDF, is uploaded to [parthbhaip/LearnMate-AI-SDG4](https://github.com/parthbhaip/LearnMate-AI-SDG4). The repository is currently **private**. Make it public before sharing it with Lenovo evaluators so they can open the link in Section 7 of the report.

The report is personalized for Parth Ramchandra Bhaip. The blank institute, batch and date fields from the draft cover were removed. Existing screenshots show the prototype interface and sample interactions; capture fresh screenshots on your own laptop if your mentor requests device-specific evidence.
## Suggested screenshot evidence

After running the application locally, capture:

1. The initial homepage showing the chatbot and topic selector.
2. A question and its matched study-note answer.
3. The quiz question and feedback after checking an answer.

The screenshots included in this package show the actual browser interface with deterministic example responses corresponding to the tested retrieval and quiz logic. The backend endpoints were separately exercised by the automated tests. When you run the complete app on your own laptop, capture fresh screenshots as your own proof of work if required by your mentor.

## License

MIT. See `LICENSE`.
