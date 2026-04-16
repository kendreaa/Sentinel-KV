# Use a lightweight Python image
FROM python:3.9-slim

# Set the working directory inside the container
WORKDIR /app

# Copy our code into the container
COPY main.py .

# Install the necessary cloud libraries
RUN pip install fastapi uvicorn

# Open port 8000 for the world to see
EXPOSE 8000

# The command to start the node when the container boots up
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]