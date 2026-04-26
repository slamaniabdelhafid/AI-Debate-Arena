
<p align="center">
  <img src="assets/screenshots/logo.png" width="200">
</p>

<h1 align="center">AI Debate Arena — Qwen3 Edition</h1>

<p align="center">
  Multi-agent AI debate system powered by Qwen3-30B via OpenRouter (Free Tier)
</p>

<p align="center">
  <a href="https://www.python.org/">
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python">
  </a>
  <a href="https://openrouter.ai/">
    <img src="https://img.shields.io/badge/OpenRouter-Free_Tier-000000?logo=OpenAI&logoColor=white" alt="OpenRouter">
  </a>
  <a href="#">
    <img src="https://img.shields.io/badge/Qwen3--30B-AI_Model-blue" alt="Qwen3">
  </a>
</p>

---

## Overview

**AI Debate Arena** is a multi-agent system where AI models engage in structured debates on given topics.  
This version uses **Qwen3-30B** through OpenRouter’s free tier, making it accessible without requiring a paid API.

Perfect for:
- Experimenting with multi-agent reasoning
- Comparing arguments across perspectives
- Building AI-powered discussion tools

---

## Setup

### 1 — Get your OpenRouter API key

1. Visit: https://openrouter.ai  
2. Sign up or log in  
3. Navigate to **Keys → Create Key**  
4. Copy your API key (`sk-or-...`)

>  Free tier available — no credit card required, with generous daily limits.

---



---

###  —2 Install dependencies & run

```bash
pip install -r requirements.txt
python app.py
```

---

##  Usage

Once the app is running, open your browser and go to:

```
http://localhost:5000
```

Start a debate, choose a topic, and watch multiple AI agents argue different perspectives.

---

##  Features

*  Multi-agent debate system
*  Powered by Qwen3-30B
*  Free-tier friendly (via OpenRouter)
*  Simple local setup
*  Web interface for interaction

---

##  Project Structure (example)

```
.
├── app.py
├── requirements.txt
├── .env
└── assets/
    └── screenshots/
```


---

##  Screenshots

###  Main Interface

<p align="center">
  <img src="assets/screenshots/home.png" width="800">
</p>


---

###  Debate in Action

<p align="center">
  <img src="assets/screenshots/debate.png" width="800">
</p>



