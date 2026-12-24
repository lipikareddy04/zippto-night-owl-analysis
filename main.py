import pandas as pd

orders = pd.read_csv("zippto raw data/orders.csv")

print(orders.head())

print("Dataset shape:")
print(orders.shape)

print("Column names:")
print(orders.columns.tolist())

print("Dataset information:")
orders.info()

print("Missing values:")
print(orders.isnull().sum())

print("Order statuses:")
print(orders["status"].value_counts())

print("City names:")
print(orders["city"].value_counts())

print("Source systems:")
print(orders["source_system"].value_counts())

print("Test orders:")
print(orders["is_test"].value_counts())

print("Exact duplicate rows:")
print(orders.duplicated().sum())
# Load supporting datasets
stores = pd.read_csv("zippto raw data/stores.csv")
customers = pd.read_csv("zippto raw data/customers.csv")
riders = pd.read_csv("zippto raw data/riders.csv")
experiment = pd.read_csv("zippto raw data/experiment_assignment.csv")

# Inspect stores
print("Stores dataset:")
print(stores.shape)
print(stores.head())

# Inspect customers
print("Customers dataset:")
print(customers.shape)
print(customers.head())

# Inspect riders
print("Riders dataset:")
print(riders.shape)
print(riders.head())

# Inspect experiment assignments
print("Experiment dataset:")
print(experiment.shape)
print(experiment.head())
# Load supporting datasets
stores = pd.read_csv("zippto raw data/stores.csv")
customers = pd.read_csv("zippto raw data/customers.csv")
riders = pd.read_csv("zippto raw data/riders.csv")
experiment = pd.read_csv("zippto raw data/experiment_assignment.csv")

# Inspect stores
print("Stores dataset:")
print(stores.shape)
print(stores.head())

# Inspect customers
print("Customers dataset:")
print(customers.shape)
print(customers.head())

# Inspect riders
print("Riders dataset:")
print(riders.shape)
print(riders.head())

# Inspect experiment assignments
print("Experiment dataset:")
print(experiment.shape)
print(experiment.head())