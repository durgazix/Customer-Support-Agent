from fastapi import APIRouter, Depends

from app.models.schemas import LoginRequest, TokenResponse
from app.routes.auth import authenticate_user, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    user = authenticate_user(request.email, request.password)
    if not user:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token(user["email"], user["role"], user["name"])
    return TokenResponse(
        access_token=token,
        role=user["role"],
        name=user["name"],
    )
