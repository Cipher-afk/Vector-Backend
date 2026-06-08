from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI


def register_middleware(app: FastAPI):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5500"],  # allows react to connect with fastapi
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
