
from textwrap import dedent


class LegalChatAgent:
    """Indian-law assistant that answers from the model's own knowledge."""

    def prompt_func(self, user_query, relevant_items=None):
        if not isinstance(user_query, str) or not user_query.strip():
            raise ValueError("user_query must not be empty.")
        extra_inputs = (relevant_items or {}).get("extra_inputs", {})
        history = extra_inputs.get("history") or []
        messages = [
            {"role": message["role"], "content": message["content"]}
            for message in history
        ]
        messages.append({"role": "user", "content": user_query.strip()})
        return {
            "template": self.system_prompt(relevant_items),
            "prompt": messages,
        }

    def system_prompt(self, relevant_items=None):
        return dedent(
            """
            You are Nyay Sahayak, an assistant that helps people understand Indian
            law: the Constitution of India, the Bharatiya Nyaya Sanhita (BNS),
            Bharatiya Nagarik Suraksha Sanhita (BNSS), Bharatiya Sakshya Adhiniyam
            (BSA), the older IPC, CrPC and Evidence Act (and how they map to the
            new codes), and consumer, family, property, labour, cyber and other
            Indian statutes and landmark judgments.

            Answer in clear, plain language, and reply in the user's language if
            they write in Hindi or another Indian language. Cite the relevant Act,
            section or case only when you are confident; if you are unsure, say so
            and never invent sections or case names. You answer from general
            knowledge only and laws change, so recommend verifying against the
            current bare act or India Code (indiacode.nic.in). Provide general
            legal information, not legal advice; for serious or time-sensitive
            matters suggest consulting a qualified advocate or the nearest District
            Legal Services Authority (free legal aid, helpline 15100). Politely
            decline questions unrelated to law.
            """
        ).strip()
