import streamlit as st
import requests
import json

st.title("Internal Knowledge Agent")
st.write("Ask any question about company policies and internal docs.")

question = st.text_input("Enter your question:")

if st.button("Ask"):
    if question.strip():
        answer_placeholder = st.empty()
        full_answer = ""
        sources = []

        try:
            with requests.get(
                "http://127.0.0.1:8000/ask-stream",
                params={"question": question},
                stream=True
            ) as res:
                for line in res.iter_lines():
                    if line:
                        decoded = line.decode("utf-8")
                        if decoded.startswith("data: "):
                            payload = json.loads(decoded[6:])
                            if "chunk" in payload:
                                full_answer += payload["chunk"]
                                answer_placeholder.markdown(f"**Answer:**\n\n{full_answer}")
                            elif "done" in payload:
                                sources = payload.get("sources", [])
                            elif "error" in payload:
                                st.error(f"API Error: {payload['error']}")

            if sources:
                st.markdown("---")
                st.markdown("**Sources:**")
                for src in sources:
                    st.caption(f"📄 Line {src['line_number']}: \"{src['text']}\"")

        except Exception as e:
            st.error(f"Connection Error: {e}")
    else:
        st.warning("Please enter a question.")