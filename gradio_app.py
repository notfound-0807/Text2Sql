import os

from backend import GeminiSQLBot


def _require_key() -> None:
    if not (os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")):
        raise RuntimeError(
            "Missing API key. Set GOOGLE_API_KEY (preferred) or GEMINI_API_KEY in your environment."
        )


def main() -> None:
    _require_key()

    import gradio as gr

    bot = GeminiSQLBot(db_path="backend/GeoQuery.db")

    def ask(question: str):
        try:
            out = bot.run(question)
            sql = out.get("sql", "")
            rows = out.get("rows", [])
            answer = out.get("answer", "")
            err = out.get("error")
            trace = out.get("trace")
            if err:
                answer = f"{answer}\n\n[debug] {err}"
                if trace:
                    answer += f"\n\n[trace]\n{trace}"
            return sql, str(rows), answer
        except Exception as e:
            import traceback

            return (
                "",
                "[]",
                f"Unhandled error: {e}\n\n[trace]\n{traceback.format_exc()}",
            )

    demo = gr.Interface(
        fn=ask,
        inputs=gr.Textbox(lines=2, label="Ask a question about the database"),
        outputs=[
            gr.Textbox(label="Generated SQL"),
            gr.Textbox(label="SQL Result (rows)"),
            gr.Textbox(label="Final Answer"),
        ],
        title="SQL Chatbot (Gemini + SQLite)",
        description="Powered by Gemini via langchain-google-genai.",
    )
    demo.launch(share=True)


if __name__ == "__main__":
    main()
