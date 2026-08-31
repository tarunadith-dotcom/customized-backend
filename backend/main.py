
from fastapi import FastAPI, Form, UploadFile, File, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from datetime import datetime
import json
import shutil
import uuid
import secrets

app = FastAPI(
    title="CUSTOMIZED API"
)

# =========================
# CORS
# =========================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# FILE PATHS
# =========================

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ORDERS_FILE = BASE_DIR / "orders.json"

if not ORDERS_FILE.exists():
    with open(ORDERS_FILE, "w", encoding="utf-8") as file:
        json.dump([], file, indent=4)


# =========================
# ADMIN LOGIN
# =========================

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "customized123"

# Temporary login tokens
active_tokens = set()


# =========================
# AUTHENTICATION
# =========================

@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...)
):

    if (
        username != ADMIN_USERNAME
        or password != ADMIN_PASSWORD
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    token = secrets.token_urlsafe(32)

    active_tokens.add(token)

    return {
        "success": True,
        "message": "Login successful",
        "token": token
    }


def verify_token(authorization: str | None):

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication format"
        )

    token = authorization.replace("Bearer ", "", 1)

    if token not in active_tokens:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return True


# =========================
# LOGOUT
# =========================

@app.post("/logout")
def logout(
    authorization: str | None = Header(None)
):

    verify_token(authorization)

    token = authorization.replace("Bearer ", "", 1)

    active_tokens.discard(token)

    return {
        "success": True,
        "message": "Logged out successfully"
    }


# =========================
# DATABASE FUNCTIONS
# =========================

def load_orders():

    with open(
        ORDERS_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def save_orders(orders):

    with open(
        ORDERS_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            orders,
            file,
            indent=4
        )


# =========================
# HOME
# =========================

@app.get("/")
def home():

    return {
        "message": "CUSTOMIZED backend is running!"
    }


# =========================
# CREATE ORDER
# =========================

@app.post("/orders")
async def create_order(
    name: str = Form(...),
    whatsapp: str = Form(...),
    pant_type: str = Form(...),
    description: str = Form(...),
    deadline: str = Form(...),
    reference: UploadFile | None = File(None)
):

    order_id = (
        "CUS-" +
        str(uuid.uuid4())[:8].upper()
    )

    reference_filename = None

    if reference and reference.filename:

        extension = Path(
            reference.filename
        ).suffix

        reference_filename = (
            order_id + extension
        )

        reference_path = (
            UPLOAD_DIR /
            reference_filename
        )

        with open(
            reference_path,
            "wb"
        ) as buffer:

            shutil.copyfileobj(
                reference.file,
                buffer
            )

    order = {

        "id": order_id,

        "name": name,

        "whatsapp": whatsapp,

        "pant_type": pant_type,

        "description": description,

        "deadline": deadline,

        "reference": reference_filename,

        "status": "New",

        "quotation": None,

        "created_at":
            datetime.now().isoformat()
    }

    orders = load_orders()

    orders.append(order)

    save_orders(orders)

    return {

        "success": True,

        "message":
            "Custom order received successfully!",

        "order": order
    }


# =========================
# GET ALL ORDERS
# =========================

@app.get("/orders")
def get_orders(
    authorization: str | None = Header(None)
):

    verify_token(authorization)

    orders = load_orders()

    return {

        "success": True,

        "count": len(orders),

        "orders": orders
    }


# =========================
# GET SINGLE ORDER
# =========================

@app.get("/orders/{order_id}")
def get_order(
    order_id: str,
    authorization: str | None = Header(None)
):

    verify_token(authorization)

    orders = load_orders()

    for order in orders:

        if order["id"] == order_id:

            return {

                "success": True,

                "order": order
            }

    raise HTTPException(
        status_code=404,
        detail="Order not found"
    )


# =========================
# UPDATE STATUS
# =========================

@app.put("/orders/{order_id}/status")
def update_status(
    order_id: str,
    status: str,
    authorization: str | None = Header(None)
):

    verify_token(authorization)

    allowed_statuses = [

        "New",

        "Quote Sent",

        "In Progress",

        "Completed",

        "Cancelled"
    ]

    if status not in allowed_statuses:

        raise HTTPException(
            status_code=400,
            detail="Invalid order status"
        )

    orders = load_orders()

    for order in orders:

        if order["id"] == order_id:

            order["status"] = status

            save_orders(orders)

            return {

                "success": True,

                "message":
                    "Order status updated",

                "order": order
            }

    raise HTTPException(
        status_code=404,
        detail="Order not found"
    )


# =========================
# ADD / UPDATE QUOTATION
# =========================

@app.put("/orders/{order_id}/quotation")
def add_quotation(
    order_id: str,
    amount: float,
    authorization: str | None = Header(None)
):

    verify_token(authorization)

    if amount <= 0:

        raise HTTPException(
            status_code=400,
            detail="Quotation must be greater than ₹0"
        )

    orders = load_orders()

    for order in orders:

        if order["id"] == order_id:

            order["quotation"] = amount

            order["status"] = "Quote Sent"

            save_orders(orders)

            return {

                "success": True,

                "message":
                    "Quotation saved successfully",

                "order": order
            }

    raise HTTPException(
        status_code=404,
        detail="Order not found"
    )

