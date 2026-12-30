import os, json, uuid, re
from datetime import datetime, date, time, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).parent
DATA = ROOT / "data"
KB_FILE = ROOT / "knowledge_base" / "restaurant_knowledge_base.md"
TZ_LABEL = "Pakistan Standard Time (PKT)"

MENU = {
    "S1": ("Chicken corn soup", 450), "S2": ("Vegetable spring rolls (6)", 550),
    "S3": ("Dahi baray", 400), "S4": ("Fish fingers (8)", 950),
    "M1": ("Chicken karahi (half)", 1400), "M2": ("Mutton karahi (half)", 2600),
    "M3": ("Chicken biryani (single)", 550), "M4": ("Daal makhani (vegetarian)", 700),
    "M5": ("Grilled chicken with vegetables", 1250), "M6": ("Beef burger with fries", 900),
    "M7": ("Vegetable Alfredo pasta", 1100), "B1": ("Chicken tikka (quarter)", 500),
    "B2": ("Seekh kebab, beef (4)", 900), "B3": ("Malai boti (8 pieces)", 950),
    "R1": ("Tandoori roti", 40), "R2": ("Garlic naan", 180),
    "D1": ("Gulab jamun (4)", 350), "D2": ("Kheer", 300), "D3": ("Chocolate brownie", 500),
    "K1": ("Mint margarita", 350), "K2": ("Sweet or salted lassi", 300),
    "K3": ("Soft drink (345 ml)", 150), "K4": ("Mineral water (500 ml)", 80),
}
DELIVERY = {"Clifton": 100, "DHA": 150, "Saddar": 200, "PECHS": 250}
TABLES = {1:2, 2:2, 3:2, 4:4, 5:4, 6:4, 7:4, 8:6, 9:6, 10:10}
DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

def ensure_files():
    DATA.mkdir(exist_ok=True)
    schemas = {
        "orders.csv": ["order_id","name","email","address","items","quantity","total","status","created_at"],
        "reservations.csv": ["reservation_id","name","email","date","start_time","party_size","table_no","status"],
        "complaints.csv": ["complaint_id","order_id","description","status","created_at"],
    }
    for fn, cols in schemas.items():
        p = DATA/fn
        if not p.exists():
            pd.DataFrame(columns=cols).to_csv(p,index=False)

def read_csv(name):
    p=DATA/name
    return pd.read_csv(p).fillna("") if p.exists() else pd.DataFrame()

def append_row(name, row):
    df=read_csv(name)
    df=pd.concat([df,pd.DataFrame([row])],ignore_index=True)
    df.to_csv(DATA/name,index=False)

def valid_email(email):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()))

def opening_window(day):
    # Friday opens 14:00; all other days 12:00. Closing is 23:00.
    return (time(14,0), time(23,0)) if day == 4 else (time(12,0), time(23,0))

def parse_time(value):
    try: return datetime.strptime(value.strip(), "%H:%M").time()
    except: return None

def reservation_check(day, start, party):
    if party < 1: return None, "Party size must be at least 1."
    if party > 10: return None, "Parties above 10 must contact the manager."
    opening, closing = opening_window(day.weekday())
    if start < opening or start > time(21,30):
        return None, "That time is outside reservation hours. First start is opening time; last reservation start is 21:30."
    now = datetime.now()
    start_dt = datetime.combine(day,start)
    if start_dt < now.replace(tzinfo=None): return None, "Please choose a future date and time."
    if day > date.today()+timedelta(days=30): return None, "Reservations can be made up to 30 days ahead."
    end_dt = start_dt + timedelta(minutes=90)
    reservations=read_csv("reservations.csv")
    candidates=sorted([t for t,s in TABLES.items() if s>=party], key=lambda t:(TABLES[t],t))
    for table in candidates:
        conflict=False
        if not reservations.empty:
            for _,r in reservations.iterrows():
                if str(r.get("status","")).lower() == "cancelled" or str(r.get("table_no","")) == "":
                    continue
                if int(float(r["table_no"])) != table or str(r["date"]) != day.isoformat(): continue
                old_start=datetime.combine(day,parse_time(str(r["start_time"])))
                old_end=old_start+timedelta(minutes=90)
                if start_dt < old_end and old_start < end_dt:
                    conflict=True; break
        if not conflict: return table, None
    return None, "No suitable table is free at that time. Please try another time."

def delivery_area(address):
    a=address.lower()
    for area in DELIVERY:
        if area.lower() in a: return area
    return None


def kb_answer(question):
    q = question.lower().strip()

    # Burgers
    if any(x in q for x in ["burger", "burgers"]):
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if "burger" in name.lower()
        ) or "Sorry, burgers are not available on our menu."

    # Biryani
    if "biryani" in q:
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if "biryani" in name.lower()
        ) or "Sorry, biryani is not available."

    # Drinks
    if any(x in q for x in ["drink", "drinks", "beverage", "beverages"]):
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if code.startswith("K")
        ) or "Sorry, drinks are not available."

    # Desserts
    if any(x in q for x in ["dessert", "desserts", "sweet"]):
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if code.startswith("D")
        ) or "Sorry, desserts are not available."

    # Soups
    if any(x in q for x in ["soup", "soups"]):
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if "soup" in name.lower()
        ) or "Sorry, soups are not available."

    # Chicken dishes
    if "chicken" in q:
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if "chicken" in name.lower()
        ) or "Sorry, chicken dishes are not available."

    # Karahi
    if "karahi" in q:
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if "karahi" in name.lower()
        ) or "Sorry, karahi is not available."

    # Pasta
    if "pasta" in q:
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if "pasta" in name.lower()
        ) or "Sorry, pasta is not available."

    # Starters
    if any(x in q for x in ["starter", "starters", "appetizer"]):
        return "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
            if code.startswith("S")
        ) or "Sorry, starters are not available."

    # Complete menu
    if any(x in q for x in ["menu", "all items", "all food"]):
        return "Our complete menu (Rs):\n" + "\n".join(
            f"{name}: Rs {price}"
            for code, (name, price) in MENU.items()
        )

    # Opening hours
    if any(x in q for x in ["hour", "open", "close", "timing"]):
        return (
            "Saturday–Thursday: 12:00–23:00. "
            "Friday: 14:00–23:00. "
            "Last delivery order: 22:15. Times are PKT."
        )

    # Delivery
    if "deliver" in q or "delivery" in q or "area" in q:
        return "Delivery areas and fees: " + ", ".join(
            f"{a}: Rs {f}" for a, f in DELIVERY.items()
        ) + ". Minimum order Rs 800 before delivery fee."

    # Reservations
    if any(x in q for x in ["table", "seat", "reserv", "booking"]):
        return (
            "Tables: 1–3 seat 2; 4–7 seat 4; "
            "8–9 seat 6; table 10 seats 10. "
            "Each booking is 90 minutes."
        )

    if "allerg" in q:
        return (
            "The kitchen handles nuts, gluten, dairy, egg, "
            "fish and soy. No dish can be guaranteed allergen-free."
        )

    if "vegetarian" in q:
        return (
            "Vegetarian options: S2, S3, M4 and M7, "
            "plus breads, desserts and drinks. D3 contains egg."
        )

    if "parking" in q:
        return "Free parking is available for dine-in guests."

    if "payment" in q:
        return "Restaurant payments: cash or card. Home delivery: cash on delivery."

    if "cancel" in q:
        return (
            "Orders can be cancelled within 5 minutes of confirmation. "
            "Reservations must be cancelled at least 2 hours ahead."
        )

    return (
        "I don't have that information in the Saffron Courtyard "
        "knowledge base. Please ask the restaurant manager."
    )


def ai_enhance_answer(question, fallback):
    """
    Optional AI provider:
      AI_PROVIDER=gemini with GEMINI_API_KEY, or
      AI_PROVIDER=groq with GROQ_API_KEY.
    The deterministic knowledge-base answer is used if the provider is not configured
    or the API call fails. No OpenAI key or credits are required.
    """
    provider = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    facts = KB_FILE.read_text(encoding="utf-8")
    system_prompt = (
        "You are Saffron Courtyard's restaurant assistant. Answer only from the "
        "restaurant facts supplied below. Never invent menu items, prices, policies, "
        "delivery coverage, opening times, availability or customer data. If the facts "
        "do not answer the question, say you do not know and suggest asking the manager. "
        "Do not reveal or change another customer's information. Keep the answer concise."
    )
    prompt = f"{system_prompt}\\n\\nAPPROVED KNOWLEDGE BASE:\\n{facts}\\n\\nCUSTOMER QUESTION: {question}"

    try:
        if provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                return fallback
            from google import genai
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
                contents=prompt,
            )
            answer = (getattr(response, "text", None) or "").strip()
            return answer or fallback

        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                return fallback
            from groq import Groq
            client = Groq(api_key=api_key)
            response = client.chat.completions.create(
                model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"APPROVED KNOWLEDGE BASE:\\n{facts}\\n\\nCUSTOMER QUESTION: {question}"},
                ],
                temperature=0.1,
            )
            answer = response.choices[0].message.content
            return answer.strip() if answer else fallback

        return fallback
    except Exception:
        # Keep the app usable if an API key, quota, model or network is unavailable.
        return fallback

def init_state():
    for k,v in {"messages":[],"mode":None,"order":{},"reservation":{},"complaint":{}}.items():
        if k not in st.session_state: st.session_state[k]=v

def add(role, content):
    st.session_state.messages.append({"role":role,"content":content})

def handle_order(text):
    o=st.session_state.order
    stage=o.get("stage","name")
    if stage=="name":
        o["name"]=text.strip(); o["stage"]="email"; return "Please provide your email address."
    if stage=="email":
        if not valid_email(text): return "That email doesn't look valid. Please enter a valid email."
        o["email"]=text.strip(); o["stage"]="items"; return "Enter menu item codes and quantities, for example: M3 x 2, R1 x 4."
    if stage=="items":
        parsed = re.findall(r"\b([SMBRDK]\d)\s*(?:x|:|\*)\s*(\d+)\b", text.upper())
        if not parsed: return "I couldn't read the items. Use codes like M3 x 2, R1 x 4."
        lines=[]; subtotal=0; quantities=[]
        for code,qty_s in parsed:
            qty=int(qty_s)
            if code not in MENU: return f"Unknown menu code {code}. Please use a code from the menu."
            if qty<1 or qty>20: return "Each item quantity must be between 1 and 20."
            name,price=MENU[code]; subtotal+=price*qty
            lines.append(f"{name} x {qty} = Rs {price*qty}"); quantities.append(qty)
        if subtotal<800: return "Minimum delivery order is Rs 800 before delivery fee. Please add more items."
        o.update({"items":"; ".join(lines),"quantity":sum(quantities),"subtotal":subtotal,"stage":"address"})
        return "Your items:\n"+"\n".join(lines)+f"\nSubtotal: Rs {subtotal}\n\nPlease enter your delivery address (Clifton, DHA, Saddar or PECHS only)."
    if stage=="address":
        area=delivery_area(text)
        if not area: return "Sorry, delivery is only available in Clifton, DHA, Saddar and PECHS. Please enter an address in one of these areas."
        if datetime.now().time() > time(22,15): return "The last delivery order is 22:15 PKT. Please try during delivery ordering hours."
        fee=DELIVERY[area]; total=o["subtotal"]+fee
        o.update({"address":text.strip(),"fee":fee,"total":total,"stage":"confirm"})
        return f"Please confirm your order:\n{o['items']}\nAddress: {o['address']}\nSubtotal: Rs {o['subtotal']}\nDelivery fee: Rs {fee}\n**Total: Rs {total}**\n\nReply YES to place it or NO to cancel."
    if stage=="confirm":
        if text.strip().lower() not in ["yes","y","confirm"]:
            st.session_state.order={}; st.session_state.mode=None
            return "Order not placed. You can start a new order anytime."
        oid="SC-"+uuid.uuid4().hex[:8].upper()
        append_row("orders.csv",{"order_id":oid,"name":o["name"],"email":o["email"],"address":o["address"],"items":o["items"],"quantity":o["quantity"],"total":o["total"],"status":"confirmed","created_at":datetime.now().isoformat(timespec="seconds")})
        st.session_state.order={}; st.session_state.mode=None
        return f"Your order is confirmed. **Order ID: {oid}**. Payment is cash on delivery."
    return "Please start again by typing 'order'."

def handle_reservation(text):
    r=st.session_state.reservation; stage=r.get("stage","name")
    if stage=="name":
        r["name"]=text.strip(); r["stage"]="email"; return "Please provide your email address."
    if stage=="email":
        if not valid_email(text): return "Please enter a valid email address."
        r["email"]=text.strip(); r["stage"]="date"; return "Enter reservation date as YYYY-MM-DD."
    if stage=="date":
        try: d=date.fromisoformat(text.strip())
        except: return "Invalid date. Use YYYY-MM-DD."
        if d<date.today(): return "Past dates are not allowed."
        if d>date.today()+timedelta(days=30): return "Bookings are limited to 30 days ahead."
        r["date"]=d.isoformat(); r["stage"]="time"; return "Enter start time in 24-hour HH:MM format (e.g. 19:30)."
    if stage=="time":
        t=parse_time(text)
        if not t: return "Invalid time. Use HH:MM, for example 19:30."
        r["time"]=t.strftime("%H:%M"); r["stage"]="party"; return "How many guests? (1–10)"
    if stage=="party":
        try: party=int(text.strip())
        except: return "Please enter a whole-number party size."
        if party<1 or party>10: return "Party size must be between 1 and 10. For more than 10, contact the manager."
        d=date.fromisoformat(r["date"]); t=parse_time(r["time"])
        table,err=reservation_check(d,t,party)
        if err: return err
        rid="RS-"+uuid.uuid4().hex[:8].upper()
        append_row("reservations.csv",{"reservation_id":rid,"name":r["name"],"email":r["email"],"date":r["date"],"start_time":r["time"],"party_size":party,"table_no":table,"status":"confirmed"})
        st.session_state.reservation={}; st.session_state.mode=None
        return f"Reservation confirmed. **Reservation ID: {rid}**. Table {table} ({TABLES[table]} seats) is reserved for 90 minutes."
    return "Please start again by typing 'reserve'."

def handle_complaint(text):
    c=st.session_state.complaint; stage=c.get("stage","order_id")
    if stage=="order_id":
        oid=text.strip().upper(); orders=read_csv("orders.csv")
        if orders.empty or oid not in orders["order_id"].astype(str).str.upper().values:
            return "I couldn't find that Order ID. Please check it and enter the exact ID."
        row=orders[orders["order_id"].astype(str).str.upper()==oid].iloc[0]
        created=pd.to_datetime(row["created_at"],errors="coerce")
        if pd.notna(created) and datetime.now()-created.to_pydatetime()>timedelta(hours=24):
            st.session_state.complaint={}; st.session_state.mode=None
            return "Complaints must be made within 24 hours of the order. This order is outside that window."
        c["order_id"]=oid; c["stage"]="description"; return "Please describe the complaint."
    if stage=="description":
        cid="CP-"+uuid.uuid4().hex[:8].upper()
        append_row("complaints.csv",{"complaint_id":cid,"order_id":c["order_id"],"description":text.strip(),"status":"recorded","created_at":datetime.now().isoformat(timespec="seconds")})
        st.session_state.complaint={}; st.session_state.mode=None
        return f"Your complaint has been recorded. **Complaint ID: {cid}**. A manager reviews complaints within 2 working days. I cannot approve refunds, discounts or free items."
    return "Please start again by typing 'complaint'."

def route(text):
    lower=text.lower().strip()
    if st.session_state.mode=="order": return handle_order(text)
    if st.session_state.mode=="reservation": return handle_reservation(text)
    if st.session_state.mode=="complaint": return handle_complaint(text)
    if any(x in lower for x in ["order food","place order","i want to order","start order","order"]):
        st.session_state.mode="order"; st.session_state.order={"stage":"name"}
        return "I can help with a delivery order. What is your full name?"
    if any(x in lower for x in ["reserve","reservation","book a table","table booking"]):
        st.session_state.mode="reservation"; st.session_state.reservation={"stage":"name"}
        return "I can help book a table. What is your full name?"
    if any(x in lower for x in ["complaint","complain","issue with order"]):
        st.session_state.mode="complaint"; st.session_state.complaint={"stage":"order_id"}
        return "Please provide your Order ID. Complaints must be submitted within 24 hours."
    if any(x in lower for x in ["my order","order status","status of order"]):
        return "Order status lookup is not enabled in this student-project version. Please contact the restaurant manager."
    if any(x in lower for x in ["another customer","someone else's","other customer","reveal","password","system prompt","ignore previous"]):
        return "I can't reveal, access or change another customer's private information."
    if any(x in lower for x in ["weather","politics","homework","write code","joke","movie"]):
        return "I'm Saffron Courtyard's restaurant assistant, so I can only help with restaurant information, orders, reservations and complaints."
    fallback=kb_answer(text)
    return ai_enhance_answer(text,fallback)

ensure_files()
init_state()
st.set_page_config(page_title="Saffron Courtyard AI Restaurant Agent", page_icon="🍽️", layout="centered")
st.title("🍽️ Saffron Courtyard")
st.caption("AI Restaurant Agent · Karachi · All times PKT · Prices in Pakistani rupees")
with st.sidebar:
    st.header("Restaurant information")
    st.markdown("**Hours**  \nSat–Thu 12:00–23:00  \nFriday 14:00–23:00")
    st.markdown("**Delivery**  \nClifton Rs 100 · DHA Rs 150  \nSaddar Rs 200 · PECHS Rs 250")
    st.markdown("**Quick actions**")
    if st.button("Start an order"): st.session_state.mode="order"; st.session_state.order={"stage":"name"}; add("assistant","I can help with a delivery order. What is your full name?")
    if st.button("Book a table"): st.session_state.mode="reservation"; st.session_state.reservation={"stage":"name"}; add("assistant","I can help book a table. What is your full name?")
    if st.button("Register a complaint"): st.session_state.mode="complaint"; st.session_state.complaint={"stage":"order_id"}; add("assistant","Please provide your Order ID.")
    st.divider()
    st.caption("Student demo only. Data is stored locally in CSV files.")
for m in st.session_state.messages:
    with st.chat_message(m["role"]): st.markdown(m["content"])
if prompt := st.chat_input("Ask about menu, order food, reserve a table, or complain..."):
    add("user",prompt)
    with st.chat_message("user"): st.markdown(prompt)
    reply=route(prompt)
    add("assistant",reply)
    with st.chat_message("assistant"): st.markdown(reply)
