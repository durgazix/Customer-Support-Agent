from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field


class UserRole(str, Enum):
    ADMIN = "admin"
    CUSTOMER = "customer"


class RefundStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


class RefundReason(str, Enum):
    DAMAGED = "Damaged Product"
    WRONG = "Wrong Product"
    MISSING = "Missing Item"
    DEFECTIVE = "Defective Product"
    LATE = "Late Delivery"
    CHANGED_MIND = "Changed Mind"
    EXPIRED = "Expired Refund Window"


class RefundRequestInfo(BaseModel):
    requested: bool = False
    reason: Optional[str] = None
    request_date: Optional[str] = None
    evidence_uploaded: bool = False


class CustomerProfile(BaseModel):
    customer_id: str
    name: str
    email: str
    phone: str
    membership: str
    order_id: str
    product: str
    price: float
    purchase_date: str
    delivery_date: str
    status: str
    is_digital: bool = False
    refund_request: RefundRequestInfo = Field(default_factory=RefundRequestInfo)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    name: str


class ChatRequest(BaseModel):
    order_id: str
    message: str
    session_id: Optional[str] = None
    with_tts: bool = False


class ChatResponse(BaseModel):
    session_id: str
    response: str
    decision: Optional[str] = None
    reasoning_logs: list[str] = []
    refund_status: Optional[str] = None
    phase: Optional[str] = None
    audio_base64: Optional[str] = None


class VoiceChatRequest(BaseModel):
    order_id: str
    session_id: Optional[str] = None


class VoiceChatResponse(BaseModel):
    session_id: str
    transcript: str
    response: str
    audio_base64: Optional[str] = None
    decision: Optional[str] = None
    reasoning_logs: list[str] = []
    phase: Optional[str] = None
    refund_status: Optional[str] = None


class RefundRequestCreate(BaseModel):
    order_id: str
    reason: str
    description: Optional[str] = None


class RefundRecord(BaseModel):
    id: Optional[str] = None
    order_id: str
    customer_id: str
    customer_name: str
    reason: str
    status: RefundStatus = RefundStatus.PENDING
    decision_explanation: Optional[str] = None
    reasoning_logs: list[str] = []
    evidence_files: list[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AgentLogEntry(BaseModel):
    id: Optional[str] = None
    order_id: str
    session_id: str
    step: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DashboardStats(BaseModel):
    total_requests: int = 0
    approved: int = 0
    denied: int = 0
    pending: int = 0
    approval_rate: float = 0.0


class AgentState(BaseModel):
    order_id: str
    session_id: str
    user_message: str = ""
    customer: Optional[dict[str, Any]] = None
    policy_context: str = ""
    policies_retrieved: list[str] = []
    reasoning_logs: list[str] = []
    eligibility: Optional[str] = None
    evidence_valid: bool = False
    decision: Optional[str] = None
    explanation: str = ""
    refund_status: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True
