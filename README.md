# ShopSmart Retail — AI-Powered Product Category Classification System

> **AI / ML Internship Project** | Level: Intermediate | Industry: E-commerce / Retail

An end-to-end machine learning system that automatically predicts the category of an e-commerce product using its title and description. Built with a professional SaaS-style dashboard, real-time model training, and a complete REST API backend.

---

## Project Overview

ShopSmart Retail solves the problem of manual product categorization in e-commerce. When a seller uploads a new product, the system uses a trained NLP classifier (TF-IDF + Logistic Regression / Naive Bayes) to predict the correct product category instantly, with a confidence score.

**Dataset:** ~5,000 synthetic product records across 12 real-world categories  
**Target Accuracy:** 82%+  
**Best Achieved:** Logistic Regression typically reaches 88–94% on this dataset

---

## Features

### Machine Learning
- NLP preprocessing pipeline (cleaning, stopword removal, stemming-free normalization)
- TF-IDF vectorization with bigrams (15,000 features, sublinear TF)
- Multinomial Naive Bayes and Logistic Regression trained and compared
- Leakage-free stratified train/test split (80/20)
- Full evaluation: Accuracy, Precision, Recall, F1 Score, per-category metrics
- Confusion matrix, model comparison charts, per-category F1 chart
- Model versioning with full history

### Dashboard
- KPI cards: Total Products, Categories, Model Accuracy, Predictions, Confidence, Model Version
- Interactive Chart.js charts: category distribution, model comparison, prediction activity
- Real-time polling (30-second auto-refresh)
- Recent prediction history table

### Live Prediction
- Product Title + Description input
- Predicted category with confidence percentage
- Top-3 category predictions with confidence bars
- Example product chips for quick testing
- Prediction saved to history automatically

### Dataset Management
- Upload CSV files (drag & drop or browse)
- Dataset validation with detailed error messages
- Full CRUD: Add, Edit, Delete products
- Search and category filter
- Pagination (50 per page)
- Bulk delete with confirmation
- Download products as CSV

### Model Management
- Current model info: algorithm, version, trained date, training size, metrics
- Train new model button with real-time SSE progress stream
- Training log (stage-by-stage progress)
- Algorithm comparison chart (NB vs LR)
- Metric radar chart
- Full version history table

### Analytics
- Per-category F1 score chart
- Precision vs Recall comparison chart
- Confusion matrix image (server-generated)
- Prediction distribution pie chart
- Model training history

### Prediction History
- Full history table with search, filter, sort
- Confidence color-coded badges
- Export to CSV
- Delete individual or clear all records

### Reports & Export Center
- Summary report with KPI overview (products, categories, predictions, avg confidence)
- One-click export: Products CSV, Predictions CSV, Products JSON, Predictions JSON, Model Report JSON, Full Excel (multi-sheet)
- Export history table with format, record count, timestamp
- Side-by-side Product Comparison — predict two products and compare categories with confidence bars

### Data Quality
- Animated doughnut gauge (0–100 quality score) with letter grade (A/B/C/D)
- Issues & warnings list (missing values, duplicates, outliers, class imbalance)
- Per-column statistics (completeness, null %, average length)
- Per-category quality breakdown table

### Notifications Center
- Real-time unread badge on every page (polls every 30s)
- Category filter tabs: Training / Prediction / Dataset / Export / System
- Mark read, delete, mark all read, clear all
- Auto-generated notifications on training, low-confidence predictions, exports

### Audit Log
- Full action history: PREDICTION, PRODUCT_CREATE, MODEL_TRAIN, EXPORT, SETTINGS_CHANGE, etc.
- Filters: action type, status, date range, free-text search
- Paginated table (25 per page) with page navigation
- Export audit log as CSV, Clear log button

### Settings
- Model parameters: TF-IDF max features, LR C, NB alpha, test size
- App config: theme, refresh interval, items per page, default export format
- Notification preferences toggles (per category)
- Data retention: max export records, history/audit retention days, min confidence threshold
- Reset to defaults button

### UI/UX
- Professional SaaS admin dashboard
- Light and Dark mode (persisted in localStorage)
- Collapsible sidebar with 4 nav sections (Main / Data / Reports / System)
- Notification bell with live red badge on every page
- Fully responsive (mobile, tablet, desktop)
- Toast notifications
- Modals with confirmation dialogs
- Chart.js interactive charts

---

## Technologies

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.9+, Flask 3.0 |
| Machine Learning | Scikit-learn, TF-IDF, Multinomial Naive Bayes, Logistic Regression |
| NLP | Custom text preprocessing, stopword removal, bigram TF-IDF |
| Data | Pandas, NumPy |
| Visualization | Matplotlib, Seaborn (server), Chart.js (frontend) |
| Persistence | Joblib (model artifacts), SQLite (database) |
| Frontend | HTML5, CSS3, Vanilla JavaScript, Chart.js 4.4 |
| Icons | Font Awesome 6.5 |
| Testing | Pytest, Flask Test Client |

---

## Folder Structure

```
ShopSmart_Retail/
│
├── backend/              Flask application
│   ├── app.py            Application factory
│   ├── config.py         Configuration
│   ├── routes.py         All REST API endpoints (Blueprint)
│   ├── prediction.py     Prediction service layer
│   ├── model_manager.py  Training orchestration + SSE progress
│   └── utils.py          Shared utilities, response helpers
│
├── frontend/             HTML/CSS/JS frontend
│   ├── index.html        Landing page
│   ├── dashboard.html    Main dashboard
│   ├── prediction.html   Live prediction page
│   ├── analytics.html    Model analytics page
│   ├── dataset.html      Dataset management page
│   ├── model_management.html  Model training/management
│   ├── reports.html         Reports & summary page
│   ├── export_center.html   Export center (CSV/JSON/Excel)
│   ├── comparison.html      Side-by-side product comparison
│   ├── data_quality.html    Data quality analysis
│   ├── notifications.html   Notifications center
│   ├── audit_log.html       Audit log with filters
│   ├── settings.html        App & model settings
│   ├── css/
│   │   ├── style.css     Design system (variables, base, components)
│   │   ├── dashboard.css Layout, KPI cards, charts, prediction UI
│   │   └── responsive.css  Responsive breakpoints
│   └── js/
│       ├── dashboard.js  Dashboard KPIs, charts, polling
│       ├── prediction.js Live prediction, confidence display
│       ├── analytics.js  Analytics charts, tables
│       ├── dataset.js    CRUD, upload, pagination
│       └── model_management.js  Training, SSE progress, charts
│
├── ml/                   Machine learning modules
│   ├── generate_dataset.py  Synthetic dataset generator
│   ├── data_preprocessing.py  Text cleaning, TF-IDF pipeline
│   ├── train_model.py    Full training pipeline
│   ├── evaluate_model.py Chart generation, evaluation
│   ├── predict_category.py  Inference module (singleton)
│   ├── model_comparison.py  Comparison data helpers
│   └── visualization.py  Additional chart utilities
│
├── database/
│   ├── db.py             SQLite helpers (CRUD functions)
│   └── schema.sql        Table definitions
│
├── dataset/
│   ├── raw/              Original CSV files
│   ├── processed/        Preprocessed CSV
│   └── uploads/          User-uploaded CSVs
│
├── models/               Saved model artifacts (generated)
│   ├── shopsmart_model_v1.pkl
│   ├── vectorizer.pkl
│   ├── label_encoder.pkl
│   └── model_metadata.json
│
├── outputs/              Generated charts and reports
│   ├── confusion_matrix/
│   ├── charts/
│   ├── reports/
│   └── predictions/
│
├── tests/
│   ├── test_preprocessing.py
│   ├── test_prediction.py
│   └── test_api.py
│
├── logs/                 Application logs
├── requirements.txt      Python dependencies
├── run.py                Application entry point
├── .gitignore
└── README.md
```

---

## Installation

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)
- Windows / macOS / Linux

### Step 1 — Clone or navigate to the project
```powershell
cd "ShopSmart_Retail"
```

### Step 2 — Create a virtual environment
```powershell
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### Step 3 — Install dependencies
```powershell
pip install -r requirements.txt
```

### Step 4 — Train the model (first-time setup)
```powershell
python run.py --train
```
This will:
1. Generate the synthetic 5,000-product dataset
2. Run the NLP preprocessing pipeline
3. Train Multinomial Naive Bayes and Logistic Regression
4. Select the best model by accuracy
5. Save model artifacts to `models/`
6. Generate evaluation charts in `outputs/`

### Step 5 — Start the application
```powershell
python run.py
```

Open your browser and navigate to:
- **Landing Page:** http://127.0.0.1:5000
- **Dashboard:**   http://127.0.0.1:5000/dashboard
- **Prediction:**  http://127.0.0.1:5000/prediction
- **Analytics:**   http://127.0.0.1:5000/analytics
- **Dataset:**     http://127.0.0.1:5000/dataset
- **Model:**       http://127.0.0.1:5000/model-management
- **History:**     http://127.0.0.1:5000/history

---

## Execution Commands

| Command | Description |
|---------|-------------|
| `python run.py` | Start the web server |
| `python run.py --train` | Train model, then start server |
| `python run.py --generate` | Generate dataset only |
| `python run.py --host 0.0.0.0 --port 8080` | Custom host/port |
| `python ml/train_model.py` | Train model directly (CLI) |
| `python ml/generate_dataset.py` | Generate dataset directly |
| `python -m pytest tests/ -v` | Run all tests |
| `python -m pytest tests/ -v --tb=short` | Run tests with short traceback |
| `python -m pytest tests/test_api.py -v` | Run API tests only |
| `python -m pytest tests/test_preprocessing.py -v` | Run ML tests only |

---

## API Documentation

All endpoints return JSON in this format:
```json
{
  "success": true,
  "message": "Success",
  "data": { ... },
  "timestamp": "2024-01-15T10:30:00"
}
```

### Health
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Server and model health check |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/stats` | KPI data for dashboard |

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products` | List products (paginated, filterable) |
| POST | `/api/products` | Create a new product |
| GET | `/api/products/{id}` | Get product by ID |
| PUT | `/api/products/{id}` | Update product |
| DELETE | `/api/products/{id}` | Delete product |
| GET | `/api/products/categories` | List all categories |
| GET | `/api/products/stats` | Product statistics |
| GET | `/api/products/download` | Download all products as CSV |

**Query Parameters for GET /api/products:**
- `page` (int, default: 1)
- `per_page` (int, default: 50, max: 200)
- `search` (string) — searches title and description
- `category` (string) — filter by exact category name

### Dataset Upload
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/dataset/upload` | Upload and validate CSV file |
| POST | `/api/dataset/preview` | Preview uploaded CSV rows |
| POST | `/api/dataset/import` | Import CSV data into database |

### Prediction
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/predict` | Predict category for one product |
| POST | `/api/predict/batch` | Batch predict (up to 500 records) |
| POST | `/api/predict/reload` | Reload model artifacts from disk |

**POST /api/predict body:**
```json
{
  "product_title": "Samsung Galaxy S23",
  "description": "Latest 5G smartphone with 200MP camera",
  "save": true
}
```

**Response:**
```json
{
  "predicted_category": "Electronics",
  "confidence": 0.9234,
  "confidence_pct": "92.34%",
  "top_predictions": [
    {"category": "Electronics", "confidence": 0.9234, "confidence_pct": "92.34%"},
    {"category": "Automotive",  "confidence": 0.0421, "confidence_pct": "4.21%"},
    {"category": "Toys & Games","confidence": 0.0198, "confidence_pct": "1.98%"}
  ],
  "timestamp": "2024-01-15T10:30:00"
}
```

### Prediction History
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/history` | List prediction history (paginated) |
| DELETE | `/api/history/{id}` | Delete one prediction |
| DELETE | `/api/history/clear` | Clear all history |
| GET | `/api/history/export` | Export history as CSV |
| GET | `/api/history/stats` | Prediction statistics |

**Query Parameters for GET /api/history:**
- `page`, `per_page`, `category`, `search`
- `sort_by`: `created_at`, `confidence`, `predicted_category`
- `sort_order`: `asc`, `desc`

### Model Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/model/info` | Full model info and version history |
| POST | `/api/model/train` | Start training in background thread |
| GET | `/api/model/training/status` | Current training state (polling) |
| GET | `/api/model/training/progress` | SSE stream for live progress |
| GET | `/api/model/runs` | All model training runs from DB |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analytics/summary` | Full analytics data |
| GET | `/api/analytics/charts/list` | Available chart URLs |
| GET | `/api/analytics/charts/{name}` | Serve chart image (PNG) |

Chart names: `confusion_matrix`, `category_distribution`, `model_comparison`, `per_category_f1`

---

## Model Training Instructions

### Automatic (via run.py)
```powershell
python run.py --train
```

### Manual (Python module)
```python
from ml.train_model import run_training_pipeline
result = run_training_pipeline()
print(f"Best Model: {result['best_model']}")
print(f"Accuracy:   {result['accuracy']:.2%}")
```

### Via API (while server is running)
```bash
curl -X POST http://127.0.0.1:5000/api/model/train \
     -H "Content-Type: application/json" \
     -d "{}"
```

Then monitor progress:
```
GET http://127.0.0.1:5000/api/model/training/progress   (SSE stream)
GET http://127.0.0.1:5000/api/model/training/status     (polling)
```

### Training with custom CSV
```powershell
python run.py --train
# Or via API:
# POST /api/model/train  {"csv_path": "path/to/your/file.csv"}
```

Your CSV must have these columns:
- `product_title` (required)
- `description` (optional but improves accuracy)
- `category` (required)

---

## 12 Product Categories

| Category | Description |
|----------|-------------|
| Electronics | Phones, laptops, cameras, gaming, audio |
| Clothing | Fashion, footwear, sportswear, accessories |
| Home & Kitchen | Appliances, cookware, cleaning, storage |
| Books | Fiction, non-fiction, self-help, education |
| Sports & Fitness | Gym equipment, outdoor, yoga, cycling |
| Beauty & Personal Care | Skincare, haircare, cosmetics |
| Toys & Games | Kids toys, board games, building sets |
| Automotive | Car accessories, tools, tires, maintenance |
| Health & Wellness | Supplements, medical devices, wellness |
| Office Products | Printers, stationery, furniture, supplies |
| Food & Grocery | Beverages, snacks, pantry staples |
| Pet Supplies | Pet food, toys, grooming, accessories |

---

## Screenshots

> *After running the application, screenshots can be added here.*

| Page | URL |
|------|-----|
| Landing | http://127.0.0.1:5000 |
| Dashboard | http://127.0.0.1:5000/dashboard |
| Prediction | http://127.0.0.1:5000/prediction |
| Analytics | http://127.0.0.1:5000/analytics |
| Dataset | http://127.0.0.1:5000/dataset |
| Model Management | http://127.0.0.1:5000/model-management |
| Prediction History | http://127.0.0.1:5000/history |

---

## Troubleshooting

**"Model not trained" error on prediction page:**
```powershell
python run.py --train
```

**Port already in use:**
```powershell
python run.py --port 8080
```

**ModuleNotFoundError:**
```powershell
pip install -r requirements.txt
```

**Database issues:**
```powershell
# Delete and recreate the database
Remove-Item database\shopsmart.db
python run.py
```

**Charts not loading on analytics page:**
> Train the model first. Charts are generated during training.

---

## Project Information

| Field | Detail |
|-------|--------|
| Project Type | AI / ML Internship Project |
| Duration | 1 Month |
| Level | Intermediate |
| Industry | E-commerce / Retail |
| Dataset Size | ~5,000 products |
| Categories | 12 |
| Target Accuracy | 82%+ |

---

*Built with Python, Flask, Scikit-learn, and Chart.js*
