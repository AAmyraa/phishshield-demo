import streamlit as st
import joblib
import pandas as pd

# Load the saved model
model = joblib.load('phishing_model.pkl')

st.title('Phishing Website Detection')

# User input
url = st.text_input('Enter the URL')

# Dummy feature extraction for demo (replace this with your actual feature extraction)
features = pd.DataFrame([[0, 1, 0, 1, 0]], columns=['having_IP_Address', 'URL_Length', 'Shortining_Service', 'having_At_Symbol', 'Prefix_Suffix'])

# Predict button
if st.button('Predict'):
    prediction = model.predict(features)
    if prediction == 1:
        st.error('Warning: This is a phishing website!')
    else:
        st.success('This website is safe.')
