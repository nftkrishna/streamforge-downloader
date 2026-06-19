import uvicorn

if __name__ == "__main__":
    # Runs uvicorn server on port 8000, reload enabled for local development
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
