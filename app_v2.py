import streamlit as st
import requests

st.title("Internal Knowledge Agent")
st.write("Ask about company policies, internal docs, ticket status, or who's on call.")

# PII authorization toggle
authorized = st.checkbox("🔓 Authorized view (show full PII — emails, phone numbers)", value=False)
if authorized:
    st.caption("⚠️ Showing unmasked sensitive data")
else:
    st.caption("🔒 PII (emails, phone numbers) will be automatically redacted")

question = st.text_input("Enter your question:")

if st.button("Ask"):
    if question.strip():
        try:
            response = requests.get(
                "http://127.0.0.1:8000/ask-agent",
                params={"question": question, "authorized": authorized}
            )
            data = response.json()

            if "error" in data:
                st.error(f"API Error: {data['error']}")
            else:
                st.markdown(f"**Answer:**\n\n{data.get('answer', 'No answer returned.')}")
                st.markdown("---")

                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**Route:** `{data.get('route')}`")
                with col2:
                    if data.get("pii_redacted"):
                        st.markdown("**PII:** 🔒 Redacted")
                    elif authorized:
                        st.markdown("**PII:** 🔓 Full access")
                    else:
                        st.markdown("**PII:** — none detected")

                verification = data.get("verification") or {}
                if verification.get("grounded"):
                    st.markdown("**Verification:** ✅ Grounded")
                else:
                    st.markdown("**Verification:** ⚠️ Not fully grounded")
                    for issue in verification.get("issues", []):
                        st.caption(f"- {issue}")

                sources = data.get("sources") or []
                if sources:
                    st.markdown("**Sources:**")
                    for src in sources:
                        st.caption(f"📄 Line {src['line_number']}: \"{src['text']}\"")

                tool_result = data.get("tool_result")
                if tool_result and tool_result.get("tool"):
                    st.markdown(f"**Tool used:** `{tool_result['tool']}`")
                    st.caption(f"🔧 {tool_result['result']}")

        except Exception as e:
            st.error(f"Connection Error: {e}")
    else:
        st.warning("Please enter a question.")