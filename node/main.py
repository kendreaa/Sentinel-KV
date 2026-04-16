from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
data_store = {} # The Python dict acting as our database

class Item(BaseModel):
    value: str

# EndPoint 1: Save a value (POST)
@app.post("/storage/{key}")
def post_data(key: str, item: Item):
    data_store[key] = item.value
    return {"message": "Data saved successfully", "key": key}

# EndPoint 2: Retrieve a value (GET)
@app.get("/storage/{key}")
def get_data(key: str):
    if key not in data_store:
        raise HTTPException(status_code=404, detail="Key not found")
    return {"key": key, "value": data_store[key]}

# EndPoint 3: Heartbeat (GET)
@app.get("/health")
def health_check():
    return {"status": "healthy", "storage_count": len(data_store)}