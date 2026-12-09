import requests
import pandas as pd

data = requests.get('https://jsonplaceholder.typicode.com/todos').json()

incomplete = {}


for i in range(len(data)):
    if data[i]["completed"] == False:
        incomplete[data[i]["id"]] = {
            "userId": data[i]["userId"],
            "id": data[i]["id"],
            "title": data[i]["title"],
            "completed": data[i]["completed"]
        }

print(incomplete)

# normalized_data = pd.json_normalize(data)

# df = pd.read_json(normalized_data

# print(normalized_data.name)