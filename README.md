# Student Performance Analysis and Prediction System

A complete **One-Month Internship Project** combining **Python (Pandas & NumPy)**, **SQL (SQLite)**, **Power BI**, **Scikit-learn**, **Jupyter Notebooks**, and a **Light-Mode Multipage Streamlit Application**.

---

## Project Architecture

```text
student_performance_analysis/
├── streamlit_app.py                  # Primary Light-Mode Streamlit App (st.navigation)
├── app_pages/
│   ├── overview_dashboard.py         # KPIs, subject-wise marks, attendance & risk visuals
│   ├── student_records.py            # Search/filter records + validated Add Student form
│   ├── individual_analysis.py        # Individual student profile & peer comparison
│   ├── prediction_form.py            # Live ML predictions, metrics, confusion matrix & limits
│   └── project_info.py               # Roadmap, read-only SQL explorer, Power BI & checklist
├── utils/
│   └── data_service.py               # Cached SQLite queries, ML inference & record insertion
├── .streamlit/
│   └── config.toml                   # Locked Light Mode theme configuration
├── notebooks/
│   ├── 01_data_cleaning_and_eda.ipynb       # Week 1 deliverable (executed)
│   └── 02_ml_modeling_and_evaluation.ipynb  # Week 3 deliverable (executed)
├── python/
│   ├── generate_data.py              # Synthetic student dataset generator (1,500 records)
│   ├── etl_pipeline.py               # Cleaning, feature engineering, SQLite load & exports
│   ├── run_sql_analysis.py           # Executes analytical SQL queries & exports JSON summary
│   └── eda_charts.py                 # Generates light-mode EDA & ML evaluation figures
├── sql/
│   ├── schema.sql                    # Normalized star schema, indexes & analytical views
│   └── analytical_queries.sql        # 8 analytical SQL queries (CTEs, window functions)
├── ml/
│   └── train_models.py               # Regression & classification training + full metrics
├── models/
│   ├── score_predictor.joblib        # Saved scikit-learn regression pipeline
│   ├── risk_classifier.joblib        # Saved scikit-learn classification pipeline
│   └── metrics.json                  # R2, RMSE, MAE, Accuracy, Precision, Recall, F1, CM
├── data/
│   ├── raw/                          # Raw generated CSV files
│   ├── cleaned/                      # Cleaned dataset (students_cleaned.csv)
│   ├── powerbi/                      # Star-schema CSVs & student_performance_powerbi.xlsx
│   └── student_performance.db        # SQLite relational database
├── powerbi/
│   ├── dax_measures.dax              # Copy-paste DAX measures
│   ├── power_query_transformations.pq# Power Query M script
│   ├── theme_light.json              # Power BI Light Mode theme
│   └── POWERBI_DASHBOARD_GUIDE.md    # Step-by-step Power BI Desktop build guide
├── docs/
│   ├── 01_PROJECT_PROPOSAL_AND_PROBLEM_STATEMENT.md
│   ├── 02_DATA_DICTIONARY.md
│   ├── 03_WEEKLY_PROGRESS_REPORTS.md
│   ├── 04_TEST_CASES_AND_CHECKLIST.md
│   └── 05_USER_GUIDE_AND_FINAL_REPORT.md
├── tests/
│   └── test_project.py               # Automated ETL, SQL, ML & Streamlit AppTest suite
├── app.py                            # Optional legacy Flask dashboard
├── run_pipeline.py                   # One-command pipeline runner
└── requirements.txt                  # Python dependencies
```

---

## Quick Start

### 1. Run the Complete Pipeline
```bash
cd student_performance_analysis
python run_pipeline.py
```

### 2. Launch the Streamlit Application (Recommended)
```bash
streamlit run streamlit_app.py
```

### 3. Run Automated Tests
```bash
python -m unittest discover -s tests -v
```

### 4. Open Power BI Assets
Follow [powerbi/POWERBI_DASHBOARD_GUIDE.md](powerbi/POWERBI_DASHBOARD_GUIDE.md) to load `data/powerbi/student_performance_powerbi.xlsx`, apply `powerbi/theme_light.json`, and paste the measures from `powerbi/dax_measures.dax`.
