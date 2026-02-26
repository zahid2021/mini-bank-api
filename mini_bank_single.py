# ============================================================
#   Jazz Cash - Mini Bank Backend
#   FastAPI + PostgreSQL + JWT Authentication
# ============================================================
# SETUP (only once):
#   1. pip install fastapi uvicorn sqlalchemy psycopg2-binary python-jose passlib[bcrypt] pydantic[email] python-multipart
#   2. Create database: CREATE DATABASE mini_bank;
#   3. Run: uvicorn mini_bank_single:app --reload
#   4. Open: http://localhost:8000/docs
# ============================================================

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
from typing import Optional, List
import enum, random, string

# ============================================================
# CONFIGURATION
# ============================================================
DATABASE_URL = "postgresql://zahid@localhost:5432/mini_bank"
SECRET_KEY = "jazzcash-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

# ============================================================
# BANK DETECTION
# ============================================================
def detect_bank(number: str) -> str:
    n = number.strip().replace(" ", "").replace("-", "")
    # 13 digit = internal account number
    if len(n) == 13 and n.isdigit():
        return "Internal Account"
    # Phone number = detect mobile bank
    p = n[:4]
    banks = {
        ("0300","0301","0302","0303","0304","0305","0306","0307","0308","0309","0310","0311","0312","0313","0314","0315","0316","0317","0318","0319","0320","0321","0330","0331","0332","0333","0334","0335","0336","0337","0338","0339","0340","0341","0342","0343","0344"): "Jazz Cash",
        ("0345","0346","0347","0348"): "Easypaisa",
        ("0169","0170","0171"): "HBL - Habib Bank Limited",
        ("0200","0201","0202"): "Bank Alfalah",
        ("0500","0501","0502"): "Allied Bank Limited",
        ("0600","0601","0602"): "Meezan Bank",
        ("0400","0401","0402"): "MCB Bank",
        ("0700","0701","0702"): "Bank Al-Habib",
    }
    for prefixes, bank_name in banks.items():
        if p in prefixes:
            return bank_name
    return "Unknown Bank"

# ============================================================
# DATABASE SETUP
# ============================================================
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============================================================
# MODELS
# ============================================================
class TransactionType(str, enum.Enum):
    SEND = "send"
    RECEIVE = "receive"
    DEPOSIT = "deposit"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    account_number = Column(String, unique=True, index=True, nullable=False)
    balance = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_transactions = relationship("Transaction", foreign_keys="Transaction.sender_id", back_populates="sender")
    received_transactions = relationship("Transaction", foreign_keys="Transaction.receiver_id", back_populates="receiver")

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    amount = Column(Float, nullable=False)
    transaction_type = Column(Enum(TransactionType), nullable=False)
    description = Column(String, nullable=True)
    receiver_bank = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_transactions")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="received_transactions")

# ============================================================
# SCHEMAS
# ============================================================
class UserSignup(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    account_number: str
    balance: float
    created_at: datetime
    class Config:
        from_attributes = True

class SendPayment(BaseModel):
    receiver_phone: str
    amount: float
    description: Optional[str] = None

class DepositAmount(BaseModel):
    amount: float

class TransactionResponse(BaseModel):
    id: int
    sender_id: Optional[int]
    receiver_id: Optional[int]
    amount: float
    transaction_type: TransactionType
    description: Optional[str]
    receiver_bank: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

# ============================================================
# UTILITIES
# ============================================================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def generate_account_number() -> str:
    return "".join(random.choices(string.digits, k=13))

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("user_id")
        if user_id is None:
            raise error
    except JWTError:
        raise error
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise error
    return user

# ============================================================
# APP
# ============================================================
app = FastAPI(
    title="Jazz Cash - Mini Bank API",
    description="Mini Bank Backend built with FastAPI + PostgreSQL + JWT",
    version="1.0.0"
)
Base.metadata.create_all(bind=engine)

# ============================================================
# AUTH ROUTES
# ============================================================
@app.post("/auth/signup", response_model=UserResponse, status_code=201, tags=["Authentication"])
def signup(data: UserSignup, db: Session = Depends(get_db)):
    """Create a new bank account"""
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.phone == data.phone).first():
        raise HTTPException(status_code=400, detail="Phone number already registered")
    while True:
        acc_no = generate_account_number()
        if not db.query(User).filter(User.account_number == acc_no).first():
            break
    user = User(full_name=data.full_name, email=data.email, phone=data.phone,
                hashed_password=hash_password(data.password), account_number=acc_no,
                balance=0.0, created_at=datetime.utcnow())
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/auth/login", response_model=Token, tags=["Authentication"])
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Login and get JWT token"""
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"access_token": create_access_token({"user_id": user.id}), "token_type": "bearer"}

@app.post("/auth/token", tags=["Authentication"])
def swagger_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Swagger UI login - enter email in username field"""
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"access_token": create_access_token({"user_id": user.id}), "token_type": "bearer"}

# ============================================================
# USER ROUTES
# ============================================================
@app.get("/users/me", response_model=UserResponse, tags=["Users"])
def get_profile(current_user: User = Depends(get_current_user)):
    """Get my profile"""
    return current_user

@app.get("/users/balance", tags=["Users"])
def get_balance(current_user: User = Depends(get_current_user)):
    """Check account balance"""
    return {"account_number": current_user.account_number, "balance": current_user.balance, "currency": "PKR"}

# ============================================================
# TRANSACTION ROUTES
# ============================================================
@app.post("/transactions/deposit", response_model=TransactionResponse, tags=["Transactions"])
def deposit(data: DepositAmount, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Deposit money into your account"""
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    current_user.balance += data.amount
    txn = Transaction(receiver_id=current_user.id, amount=data.amount,
                      transaction_type=TransactionType.DEPOSIT, description="Account Deposit",
                      receiver_bank="Jazz Cash Mini Bank", created_at=datetime.utcnow())
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn

@app.post("/transactions/send", response_model=TransactionResponse, tags=["Transactions"])
def send_payment(data: SendPayment, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Send money using phone number or account number"""
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")

    receiver_number = data.receiver_phone.strip()
    bank_name = detect_bank(receiver_number)

    if receiver_number in [current_user.phone, current_user.account_number]:
        raise HTTPException(status_code=400, detail="Cannot send money to yourself")

    receiver = db.query(User).filter(
        (User.phone == receiver_number) | (User.account_number == receiver_number)
    ).first()

    if not receiver:
        raise HTTPException(status_code=404, detail=f"Account not found. Bank detected: {bank_name}")

    if current_user.balance < data.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    current_user.balance -= data.amount
    receiver.balance += data.amount

    txn = Transaction(sender_id=current_user.id, receiver_id=receiver.id, amount=data.amount,
                      transaction_type=TransactionType.SEND, description=data.description,
                      receiver_bank=bank_name, created_at=datetime.utcnow())
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn

@app.get("/transactions/history", response_model=List[TransactionResponse], tags=["Transactions"])
def all_history(limit: int = 20, skip: int = 0, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get full transaction history"""
    return db.query(Transaction).filter(
        (Transaction.sender_id == current_user.id) | (Transaction.receiver_id == current_user.id)
    ).order_by(Transaction.created_at.desc()).offset(skip).limit(limit).all()

@app.get("/transactions/history/sent", response_model=List[TransactionResponse], tags=["Transactions"])
def sent_history(limit: int = 20, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get only sent transactions"""
    return db.query(Transaction).filter(
        Transaction.sender_id == current_user.id
    ).order_by(Transaction.created_at.desc()).limit(limit).all()

@app.get("/transactions/history/received", response_model=List[TransactionResponse], tags=["Transactions"])
def received_history(limit: int = 20, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Get only received transactions"""
    return db.query(Transaction).filter(
        Transaction.receiver_id == current_user.id
    ).order_by(Transaction.created_at.desc()).limit(limit).all()

# ============================================================
# ROOT
# ============================================================
@app.get("/", tags=["Root"])
def root():
    return {"app": "Jazz Cash - Mini Bank API", "status": "Running", "docs": "http://localhost:8000/docs"}
