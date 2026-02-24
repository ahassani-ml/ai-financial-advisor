import os
import json
import numpy as np
import pandas as pd
import joblib
import traceback
from pycaret.regression import load_model, predict_model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .ml_utils import get_groq_response

# ==========================================
# 1. LOAD MODELS GLOBALLY
# ==========================================
try:
    model_dir = os.path.join(settings.BASE_DIR, "saved_models")

    scaler = joblib.load(os.path.join(model_dir, "scaler.joblib"))
    encoder = joblib.load(os.path.join(model_dir, "encoder.joblib"))

    # Mapping: { "Frontend/Display Name" : "Exact Model Filename/Notebook Name" }
    CATEGORY_MAP = {
        "Groceries": "Potential_Savings_Groceries",
        "Transport": "Potential_Savings_Transport",
        "Eating Out": "Potential_Savings_Eating_Out",
        "Entertainment": "Potential_Savings_Entertainment",
        "Utilities": "Potential_Savings_Utilities",
        "Healthcare": "Potential_Savings_Healthcare",
        "Education": "Potential_Savings_Education",
        "Miscellaneous": "Potential_Savings_Miscellaneous",
    }

    pycaret_models = {}
    for friendly_name, model_filename in CATEGORY_MAP.items():
        # Load the model using the filename from your notebook
        path = os.path.join(model_dir, f"pycaret_model_{model_filename}")
        pycaret_models[friendly_name] = load_model(path)

    print("✅ All models and preprocessors loaded successfully!")

except Exception as e:
    print(f"❌ CRITICAL ERROR: {e}")
    traceback.print_exc()


@csrf_exempt
def predict_financials(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)

            EXCHANGE_RATES = {"MAD": 8.35, "INR": 1.0, "USD": 83.20}
            currency = data.get("currency", "MAD")
            rate = EXCHANGE_RATES.get(currency.split()[0], 1.0)

            # Map JSON to Dictionary - Use get() to prevent KeyError if field is missing
            ml_input = {
                "Income": float(data.get("income", 0)) * rate,
                "Age": int(data.get("age", 30)),
                "Dependents": int(data.get("dependents", 2)),
                "Disposable_Income": float(data.get("income", 0)) * 0.7 * rate,
                "Desired_Savings": float(data.get("income", 0))
                * float(data.get("desired_savings_pct", 0))
                / 100
                * rate,
                "Groceries": float(data.get("groceries", 0)) * rate,
                "Transport": float(data.get("transport", 0)) * rate,
                "Eating_Out": float(data.get("eating_out", 0)) * rate,
                "Entertainment": float(data.get("entertainment", 0)) * rate,
                "Utilities": float(data.get("utilities", 0)) * rate,
                "Healthcare": 200.0 * rate,
                "Education": 1000.0 * rate,
                "Miscellaneous": float(data.get("misc", 0)) * rate,
                "Occupation": data.get("occupation", "Other"),
                "City_Tier": data.get("city_tier", "Tier 1"),
            }

            input_df = pd.DataFrame([ml_input])

            # PREPROCESSING (Strict order matching Cell 22/25 of your notebook)
            num_cols = [
                "Income",
                "Age",
                "Dependents",
                "Disposable_Income",
                "Desired_Savings",
                "Groceries",
                "Transport",
                "Eating_Out",
                "Entertainment",
                "Utilities",
                "Healthcare",
                "Education",
                "Miscellaneous",
            ]
            cat_cols = ["Occupation", "City_Tier"]

            # Scaling & Encoding
            scaled_nums = scaler.transform(input_df[num_cols])
            encoded_cats = encoder.transform(input_df[cat_cols])

            # Combine
            final_df = pd.concat(
                [
                    pd.DataFrame(scaled_nums, columns=num_cols),
                    pd.DataFrame(
                        encoded_cats, columns=encoder.get_feature_names_out(cat_cols)
                    ),
                ],
                axis=1,
            )

            # PREDICTION LOOP
            preds_list = []
            friendly_names = list(CATEGORY_MAP.keys())

            for name in friendly_names:
                model = pycaret_models[name]
                res = predict_model(model, data=final_df)
                preds_list.append(res["prediction_label"].iloc[0])

            preds_user = np.array(preds_list) / rate
            total_saved = float(np.sum(preds_user))

            # BUILD RESPONSE
            result = {
                "total_saved": round(total_saved, 2),
                "goal_diff": round(
                    total_saved
                    - (
                        float(data.get("income", 0))
                        * float(data.get("desired_savings_pct", 0))
                        / 100
                    ),
                    2,
                ),
                "efficiency": round(
                    (total_saved / float(data.get("income", 1))) * 100, 1
                ),
                "top_cat": friendly_names[int(np.argmax(preds_user))],
                "chart_labels": friendly_names,
                "chart_data": preds_user.tolist(),
                "currency": currency,
            }

            # --- Improved AI Insight Prompt ---

            # We use the 'currency' variable defined earlier in the function
            # We also pull occupation and city_tier to give the AI more context for 'expert' advice
            user_occupation = data.get("occupation", "professional")
            user_city = data.get("city_tier", "Tier 1 city")
            user_income = data.get("income")
            predicted_savings = result["total_saved"]

            expert_prompt = (
                f"Act as a senior financial consultant. Analyze this financial profile: "
                f"Monthly Income: {user_income} {currency}, "
                f"Predicted Monthly Savings: {predicted_savings} {currency}. "
                f"The user is a {user_occupation} living in a {user_city}. "
                f"Provide a detailed, expert breakdown of how they can optimize their budget, "
                f"specifying which areas to cut back on and how to improve their savings efficiency."
            )

            result["ai_insight"] = get_groq_response(expert_prompt)

            return JsonResponse(result)

        except Exception as e:
            traceback.print_exc()  # Check your VS Code / CMD terminal for the red text!
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "POST required"}, status=405)


@csrf_exempt
def chat_agent(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body)
            user_msg = body.get("message")
            context = body.get("context", "No financial context provided.")

            prompt = f"Context: {context}. User asks: {user_msg}. Answer as a financial expert."
            response = get_groq_response(prompt)

            return JsonResponse({"response": response})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "POST required"}, status=405)
