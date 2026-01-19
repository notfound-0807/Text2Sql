# SQLChatBot

## About this repository
This project aims to provide a simple way to run a Text-to-SQL like chatbot.

You can use this project and with minor adjustments, create your own Text-to-SQL application for your database.


## Project specifications

1. **Python 3.8 / 3.9 / 3.10 / 3.11** is required to run the code.

2. **VS Code**: I have used VS Code as an IDE to develop and run this project. Any IDE such as PyCharm would work as well.

3. **LLM API Key**: The original version used an OpenAI API key. This repo now also includes a **Gemini (Google AI) + Colab** path.


## How to run the code
1. Clone the repository to you local machine.
2. Replace GeoQuery database with your own database in backend folder
3. Pick one backend:

   ### Option A: Original OpenAI backend
   Open `backend/gpt.py` and do the following changes:
   - Add OpenAI API Key.
   - Replace the GeoQuery database path with your own database path.
   - Update the prompts/queries as per your database.

   ### Option B: Gemini backend (recommended for Colab)
   - Use `backend/gemini_sqlbot.py` + `colab_gradio_app.py`.
   - Set `GOOGLE_API_KEY` (preferred) or `GEMINI_API_KEY` in your environment.
   - Run the included notebook: `SQL_BOT_Gemini_Colab.ipynb`
