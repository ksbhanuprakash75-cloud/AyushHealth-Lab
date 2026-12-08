# Ayush Health Lab — AI edition

1. Extract AyushHealth-AI.zip into Downloads.
2. Copy your existing healthcare CSV (or a compatible hospital.db) into the new folder.
3. Run these commands in Terminal:

    cd ~/Downloads/AyushHealth-AI
    cp ~/Downloads/healthcare_dataset.csv .
    bash Start-AyushHealth.command 8004

4. When asked for your Groq API key, paste it and press Enter. The characters
   are hidden. You can press Enter without a key to use the local assistant.
   Use a newly rotated key if an earlier key was shared in a chat.
5. Open http://127.0.0.1:8004 and click Ask Ayush. Enable Groq AI mode,
   then ask a question about the dashboard, data structures or project.
   Internet access and valid Groq API access are needed for AI answers.
6. Patient-ID commands (e.g. Search patient 25) execute locally, even in AI mode.
   The case ring and lookup timing appear after a successful search.
7. Choose a profile photo from the top-right profile menu.

No extra Python package is required. The key lives only in the server process
environment and is never written to the source, database, browser, or ZIP.
The default API model is llama-3.1-8b-instant. To select another supported
model, set GROQ_MODEL in the environment before starting the launcher.
AI mode sends the typed question to Groq, not the SQLite records, profile
photo, search results, or chat history. Do not type private patient details.
Local mode works offline. This is an educational prototype, not a clinical
triage or medical advice system. The AI may make mistakes.

All the existing patient search, case rings, benchmarks, healthcare theme
and profile features are retained.
