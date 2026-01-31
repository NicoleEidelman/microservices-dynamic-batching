from pydantic import BaseModel, Field

class JobCreate(BaseModel):
    id: str = Field(min_length=3, max_length=64)
    payload: str = Field(min_length=1, max_length=10_000)

class JobOut(BaseModel):
    id: str
    payload: str
    status: str
    result: str | None

    class Config:
        from_attributes = True