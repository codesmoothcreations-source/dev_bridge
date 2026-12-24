if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app="backend.main:app", 
        host='localhost', 
        port=5000, 
        reload=True,
    )