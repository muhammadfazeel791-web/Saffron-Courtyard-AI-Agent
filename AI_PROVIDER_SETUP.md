# Gemini or Groq setup (no OpenAI credits required)

1. Open the project folder in VS Code.
2. Copy `.env.example` and rename the copy to `.env`.
3. Choose one provider:
   - Gemini: set `AI_PROVIDER=gemini`, then paste your key after `GEMINI_API_KEY=`.
   - Groq: set `AI_PROVIDER=groq`, then paste your key after `GROQ_API_KEY=`.
4. Save `.env`, then run `pip install -r requirements.txt`.
5. Start the app with `streamlit run app.py`.

Get keys:
- Gemini: https://aistudio.google.com/app/apikey
- Groq: https://console.groq.com/keys

Never upload `.env` to GitHub. `.gitignore` already excludes it. If no key is configured or the API is unavailable, the app falls back to its fixed knowledge-base answers.
