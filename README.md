# BloomWell – A Preeclampsia Risk Monitoring System

BloomWell is a Machine Learning based healthcare web application designed to predict the risk of preeclampsia during pregnancy using maternal health parameters.

The system combines predictive analytics with wellness tracking features to support early awareness and healthier pregnancy monitoring.

---

## Features

- Preeclampsia Risk Prediction
- Prediction Confidence Analysis
- Water Reminder System
- Sleep Tracking
- Mood Monitoring
- Daily Wellness Challenges
- Downloadable Prediction Reports
- Interactive User Interface

---

## Machine Learning

The prediction system uses a Random Forest Classifier trained on maternal health data.

### Input Parameters

- Age
- Systolic Blood Pressure
- Diastolic Blood Pressure
- Blood Sugar
- Body Temperature
- Heart Rate

### Output Categories

- High Risk
- Mid Risk
- Low Risk

---

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core Programming |
| Streamlit | Web Application Framework |
| Scikit-Learn | Machine Learning |
| Pandas | Data Processing |
| NumPy | Numerical Operations |
| Matplotlib | Data Visualization |
| ReportLab | PDF Report Generation |

---

## Project Structure

BloomWell/
│
├── blush.py
├── preeclampsia_rf_model.pkl
├── requirements.txt
└── README.md

---

## How to Run the Project

Install the required libraries:

pip install -r requirements.txt

Run the Streamlit application:

streamlit run blush.py

---

## Project Objective

The objective of BloomWell is to provide an early-risk monitoring and wellness support system for pregnant women using machine learning and interactive health tracking.

---

## Disclaimer

This project is developed for educational and research purposes only. It is not intended to replace professional medical diagnosis or treatment.

---

## Developed By

Samruddhi Khade  
AI Engineering Student