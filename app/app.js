const messages = document.getElementById('messages');
const chatForm = document.getElementById('chatForm');
const questionInput = document.getElementById('questionInput');
const sendButton = document.getElementById('sendButton');
const topicSelect = document.getElementById('topicSelect');
const modeSelect = document.getElementById('modeSelect');
const quizArea = document.getElementById('quizArea');
let activeQuiz = null;

function addMessage(text, role, source = null) {
  const row = document.createElement('div');
  row.className = `message ${role === 'user' ? 'user-message' : 'bot-message'}`;
  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = role === 'user' ? 'YOU' : 'LM';
  const wrap = document.createElement('div');
  wrap.className = 'bubble-wrap';
  const sender = document.createElement('span');
  sender.className = 'sender';
  sender.textContent = role === 'user' ? 'You' : 'LearnMate';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  wrap.append(sender, bubble);
  if (source) {
    const note = document.createElement('div');
    note.className = 'source-note';
    note.textContent = `Study note: ${source}`;
    wrap.append(note);
  }
  row.append(avatar, wrap);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
}

async function askQuestion(question) {
  const clean = question.trim();
  if (!clean) return;
  addMessage(clean, 'user');
  questionInput.value = '';
  sendButton.disabled = true;
  try {
    const response = await fetch('/api/ask', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: clean, topic: topicSelect.value, mode: modeSelect.value })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Unable to process the question.');
    addMessage(result.answer, 'bot', result.source || null);
  } catch (error) {
    addMessage(error.message || 'A connection error occurred. Please try again.', 'bot');
  } finally {
    sendButton.disabled = false;
    questionInput.focus();
  }
}

chatForm.addEventListener('submit', (event) => {
  event.preventDefault();
  askQuestion(questionInput.value);
});

document.querySelectorAll('.prompt-chip').forEach((button) => {
  button.addEventListener('click', () => askQuestion(button.dataset.prompt || ''));
});

async function loadTopics() {
  try {
    const response = await fetch('/api/topics');
    const result = await response.json();
    for (const topic of result.topics || []) {
      const option = document.createElement('option');
      option.value = topic;
      option.textContent = topic;
      topicSelect.append(option);
    }
  } catch (_error) {
    // The default topic selection still allows a demo to load if this request fails.
  }
}

async function startQuiz() {
  quizArea.classList.remove('hidden');
  quizArea.textContent = 'Loading a question...';
  try {
    const response = await fetch('/api/quiz');
    const result = await response.json();
    if (!response.ok) throw new Error('Could not load quiz.');
    activeQuiz = result.question;
    renderQuiz();
  } catch (_error) {
    quizArea.textContent = 'The quiz could not be loaded. Please try again.';
  }
}

function renderQuiz() {
  quizArea.replaceChildren();
  const topic = document.createElement('div');
  topic.className = 'eyebrow';
  topic.textContent = activeQuiz.topic;
  const question = document.createElement('div');
  question.className = 'quiz-question';
  question.textContent = activeQuiz.question;
  const form = document.createElement('form');
  form.id = 'quizAnswerForm';
  activeQuiz.options.forEach((option, index) => {
    const label = document.createElement('label');
    label.className = 'quiz-option';
    const radio = document.createElement('input');
    radio.type = 'radio'; radio.name = 'quizAnswer'; radio.value = String(index); radio.required = true;
    const text = document.createElement('span'); text.textContent = option;
    label.append(radio, text); form.append(label);
  });
  const submit = document.createElement('button');
  submit.type = 'submit'; submit.className = 'quiz-submit'; submit.textContent = 'Check answer';
  form.append(submit);
  form.addEventListener('submit', checkQuizAnswer);
  quizArea.append(topic, question, form);
}

async function checkQuizAnswer(event) {
  event.preventDefault();
  const selected = new FormData(event.currentTarget).get('quizAnswer');
  if (selected === null || !activeQuiz) return;
  const response = await fetch('/api/quiz/check', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: activeQuiz.id, answer_index: Number(selected) })
  });
  const result = await response.json();
  const feedback = document.createElement('div');
  feedback.className = 'quiz-feedback';
  feedback.textContent = `${result.correct ? 'Correct. ' : 'Review this one. '}${result.feedback}`;
  quizArea.append(feedback);
  event.currentTarget.querySelectorAll('input,button').forEach((control) => { control.disabled = true; });
}

document.getElementById('newQuizButton').addEventListener('click', startQuiz);
loadTopics();
