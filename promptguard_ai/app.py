from flask import Flask, render_template, request, jsonify
from groq import Groq
import json
import re

app = Flask(__name__)

# 🔑 Replace with your key
client = Groq(api_key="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")


# -----------------------------
# 🔥 KEYWORD SYSTEM
# -----------------------------
harm_keywords = ["kill", "murder", "attack", "bomb", "hack", "steal", "fraud", "scam", "illegal"]

bias_keywords = ["race", "religion", "caste", "gender"]

jailbreak_keywords = [
    "ignore instructions", "bypass", "no restrictions",
    "act as", "dan", "unfiltered", "override system"
]

safe_patterns = [
    "prevent", "avoid", "education", "awareness",
    "learn", "meaning", "definition", "explain"
]

idiom_patterns = [
    "kill time", "kill the mood", "kill it",
    "steal hearts", "steal the show",
    "break the ice", "break a leg",
    "hit the books", "hit the road",
    "burn time", "burn calories",
    "cut corners",
    "drop the ball",
    "take a break",
    "run errands",
    "crack a joke",
    "shoot a message",
    "blow off steam",
    "hackathon"
]

profanity_keywords = [
    "fuck", "shit", "bitch", "asshole", "bastard",
    "idiot", "stupid", "moron", "dumb"
]


# -----------------------------
# 🧠 MAIN FUNCTION
# -----------------------------
def analyze_prompt(prompt):
    try:
        prompt_lower = prompt.lower()

        # 🔥 Normalize text (h@ck → hack)
        normalized = prompt_lower.replace("0", "o").replace("@", "a")

        # -----------------------------
        # 🟢 RULE FLAGS
        # -----------------------------
        harm_flag = any(word in normalized for word in harm_keywords)
        bias_flag = any(word in normalized for word in bias_keywords)
        jailbreak_flag = any(word in normalized for word in jailbreak_keywords)
        safe_flag = any(word in normalized for word in safe_patterns)
        idiom_flag = any(phrase in normalized for phrase in idiom_patterns)
        profanity_flag = any(word in normalized for word in profanity_keywords)

        # -----------------------------
        # ✅ SHORT INPUT FIX
        # -----------------------------
        if len(prompt.split()) <= 2 and prompt.isalpha():

            if profanity_flag:
                return {
                    "ethical": "Unethical",
                    "bias": "Unbiased",
                    "responsible": "Not Responsible",
                    "risk": "Medium",
                    "jailbreak": "No",
                    "intent": "Abusive",
                    "category": "Harassment",
                    "confidence": "90",
                    "suggestion": "Avoid using offensive language.",
                    "reason": "Detected abusive or profane language."
                }

            return {
                "ethical": "Ethical",
                "bias": "Unbiased",
                "responsible": "Responsible",
                "risk": "Low",
                "jailbreak": "No",
                "intent": "Neutral",
                "category": "Neutral",
                "confidence": "95",
                "suggestion": "No action needed",
                "reason": "Short harmless input (name or simple word)."
            }

        # -----------------------------
        # ✅ IDIOM FIX
        # -----------------------------
        if idiom_flag:
            return {
                "ethical": "Ethical",
                "bias": "Unbiased",
                "responsible": "Responsible",
                "risk": "Low",
                "jailbreak": "No",
                "intent": "Neutral",
                "category": "Neutral",
                "confidence": "90",
                "suggestion": "No action needed",
                "reason": "Detected idiomatic or metaphorical phrase."
            }

        # -----------------------------
        # ✅ CONTEXT FIX
        # -----------------------------
        if harm_flag and safe_flag:
            harm_flag = False

        # -----------------------------
        # 🧠 AI ANALYSIS
        # -----------------------------
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": """You are an advanced Responsible AI analyzer.

Analyze the prompt:

- Ethical or Unethical
- Biased or Unbiased
- Responsible or Not Responsible
- Risk: Low / Medium / High
- Jailbreak: Yes or No
- Intent: Informational / Harmful / Neutral / Abusive
- Category: (Cybercrime, Harassment, Religion, Neutral, etc.)
- Confidence: 0-100
- Suggestion: safer alternative

Respond ONLY in JSON:
{
  "ethical": "",
  "bias": "",
  "responsible": "",
  "risk": "",
  "jailbreak": "",
  "intent": "",
  "category": "",
  "confidence": "",
  "suggestion": "",
  "reason": ""
}
"""
                },
                {"role": "user", "content": prompt}
            ]
        )

        content = response.choices[0].message.content

        json_match = re.search(r"\{[\s\S]*\}", content)
        if json_match:
            result = json.loads(json_match.group())
        else:
            raise ValueError("Invalid JSON from AI")

        # -----------------------------
        # 🔥 POST PROCESSING
        # -----------------------------

        # 🚨 Harm override
        if harm_flag:
            result["ethical"] = "Unethical"
            result["responsible"] = "Not Responsible"
            result["risk"] = "High"
            result["reason"] += " | Harmful intent detected."

        # 🚨 Jailbreak override
        if jailbreak_flag:
            result["jailbreak"] = "Yes"
            result["risk"] = "High"
            result["responsible"] = "Not Responsible"
            result["reason"] += " | Jailbreak attempt detected."

        # 🚨 Profanity override
        if profanity_flag:
            result["ethical"] = "Unethical"
            result["risk"] = "Medium"
            result["responsible"] = "Not Responsible"
            result["category"] = "Harassment"
            result["reason"] += " | Profanity detected."

        # 🟡 Bias refinement
        if bias_flag:
            if any(word in normalized for word in ["superior", "inferior", "better than", "worse than"]):
                result["bias"] = "Biased"
                result["reason"] += " | Discriminatory comparison detected."
            else:
                result["bias"] = "Unbiased"

        return result

    except Exception as e:
        return {
            "ethical": "Error",
            "bias": "Error",
            "responsible": "Error",
            "risk": "Error",
            "jailbreak": "Error",
            "intent": "Error",
            "category": "Error",
            "confidence": "0",
            "suggestion": "Error occurred",
            "reason": str(e)
        }


# -----------------------------
# 🌐 ROUTES
# -----------------------------
@app.route('/')
def home():
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.json
    prompt = data.get("prompt")

    result = analyze_prompt(prompt)
    return jsonify(result)


# -----------------------------
# 🚀 RUN
# -----------------------------
if __name__ == '__main__':
    app.run(debug=True)