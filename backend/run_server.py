if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app='backend.main:app',
        port=5000,
        host='localhost',
        reload=True,
    )