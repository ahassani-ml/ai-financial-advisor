# AI financial advisor

Web app that looks at a monthly budget, estimates how much could be saved in each spending category, and explains the result in a chat. A Django API runs the prediction models and calls a language model through Groq; a Next.js page shows the dashboard.

## How it works

1. You enter your income, profile and spending in MAD, INR or USD.
2. One regression model per category (groceries, transport, eating out, entertainment, utilities, healthcare, education, other) predicts the possible savings.
3. `llama-3.1-8b-instant`, hosted by Groq, turns the numbers into advice and answers follow-up questions.

The models were chosen with PyCaret on `Data/data.csv` (20,000 budgets, 80/20 split). Most ended up as ridge regression, with R² between 0.60 and 0.75 depending on the category.

This is a student project, not professional financial advice.

## Structure

| Path | Content |
|---|---|
| `financial_advisor/` | Django API: `POST /api/predict/` and `POST /api/chat/` |
| `ai-financial-advisor/` | Next.js front end |
| `Data/` | Dataset, exploration and model training notebooks |
| `index.html` | Single-file version of the front end |
| `ui.py` | Earlier Streamlit version; needs a `savings_model.h5` that is not in the repository |
| `simple-lesion-classifier-oversampling-method.ipynb` | A separate skin lesion image classifier, unrelated to this app |

The front end also has [its own repository](https://github.com/DOWNLOAD-it/ai-financial-advisor-frontend).

## Run it

### 1. Create the models

The trained models are too large for the repository, so train them once. Run `Data/Models.ipynb`, then copy the eight `pycaret_model_*.pkl` files it creates, with `scaler.joblib` and `encoder.joblib`, into `financial_advisor/saved_models/`. The predictions fail without them.

### 2. Start the API

```bash
cd financial_advisor
pip install -r requirements.txt python-dotenv
python manage.py runserver
```

Create a `.env` file in `financial_advisor/` with your [Groq](https://console.groq.com) key, and never commit it:

```env
GROQ_API_KEY=your_key_here
```

The API runs at http://127.0.0.1:8000.

### 3. Start the front end

```bash
cd ai-financial-advisor
npm install
npm run dev
```

Open http://localhost:3000.
