import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score
import joblib

# Step 1: Load data
data = pd.read_csv('phishing.csv')

# Step 2: Preprocess / Feature extraction example (adjust as needed)
data['having_IP_Address'] = data['having_IP_Address'].apply(lambda x: 1 if x == 'Yes' else 0)
# Repeat for other features if needed

# Step 3: Separate features and target
X = data.drop('Result', axis=1)
y = data['Result']

# Step 4: Split data into training/testing
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Step 5: Train model
model = DecisionTreeClassifier()
model.fit(X_train, y_train)

# Step 6: Predict and evaluate
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"Model Accuracy: {accuracy * 100:.2f}%")

# Step 7: Save model
joblib.dump(model, 'phishing_model.pkl')
