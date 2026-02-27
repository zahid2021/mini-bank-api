# Jazz Cash - Mini Bank API

A Mini Bank Backend built with FastAPI + PostgreSQL + JWT Authentication.

## Features
- User Signup & Login (JWT Token)
- 13 Digit Account Number Generation
- Account Balance Check
- Deposit Money
- Send Money via Phone Number or Account Number
- Bank Detection (Jazz Cash, Easypaisa, HBL, UBL, Alfalah, Allied, Meezan, MCB, Bank Al-Habib)
- Transaction History (All / Sent / Received)

## Tech Stack
- **FastAPI** - Web Framework
- **PostgreSQL** - Database
- **SQLAlchemy** - ORM
- **JWT** - Authentication
- **Passlib** - Password Hashing

## Setup

### 1. Install Dependencies
```bash
pip install fastapi uvicorn sqlalchemy psycopg2-binary python-jose passlib[bcrypt] pydantic[email] python-multipart
```

### 2. Create Database
```bash
sudo -u postgres psql -c "CREATE DATABASE mini_bank;"
```

### 3. Update Database URL
Open `mini_bank_single.py` and update:
```python
DATABASE_URL = "postgresql://YOUR_USER@localhost:5432/mini_bank"
```

### 4. Run Server
```bash
uvicorn mini_bank_single:app --reload
```

### 5. Open Docs
```
http://localhost:8000/docs
```

## API Endpoints

### Authentication
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/auth/signup` | Create new account |
| POST | `/auth/login` | Login and get JWT token |
| POST | `/auth/token` | Swagger UI login |

### Users
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/users/me` | Get my profile |
| GET | `/users/balance` | Check balance |

### Transactions
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/transactions/deposit` | Deposit money |
| POST | `/transactions/send` | Send money |
| GET | `/transactions/history` | Full history |
| GET | `/transactions/history/sent` | Sent transactions |
| GET | `/transactions/history/received` | Received transactions |

## Supported Banks
- Jazz Cash
- Easypaisa
- HBL - Habib Bank Limited
- UBL - United Bank Limited
- Bank Alfalah
- Allied Bank Limited
- Meezan Bank
- MCB Bank
- Bank Al-Habib

## License
MIT
