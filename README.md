# 🔧 Shalika Motors - Vehicle Service & Repair Station

A full-featured mobile-first web application for managing a vehicle service station.

---

## 📱 Features

- **Store Management** – Inventory, reorder alerts, item issuance, billing
- **Repair Center** – Vehicle queue, mechanic assignment, store item usage, billing
- **Service Center** – Service types, queue management, service + parts billing
- **EV Charging** – Charging queue, rate management, session billing
- **Payroll** – Employee management, daily attendance (day in/out), monthly salary sheets
- **Revenue Collection** – Day-wise & monthly revenue, peak/low earning days (Super Admin only)

---

## 👤 Default Users

| Role | Email | Password |
|------|-------|----------|
| Super Admin | shalika@gmail.com | 1234 |
| Admin | rasika@gmail.com | 1234 |

> Super Admin sees the Revenue Collection tab. Admin does not.

---

## 🚀 Setup

### 1. Install MongoDB locally
Make sure MongoDB is running on `localhost:27017`.

### 2. Create virtual environment
```bash
python3 -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
Edit `.env` file:
```
MONGO_URI=mongodb://localhost:27017/shalika_motors
SECRET_KEY=your_secret_key_here
DEBUG=True
PORT=5000
```

> To use MongoDB Atlas later, replace `MONGO_URI` with your Atlas connection string.

### 5. Run the app
```bash
python app.py
```

Open in browser: **http://localhost:5000**

---

## 📁 Project Structure

```
shalika_motors/
├── app.py                      # Main Flask app entry point
├── requirements.txt
├── .env                        # Environment variables
├── .gitignore
├── backend/
│   ├── models/
│   │   └── user.py             # User model
│   ├── routes/
│   │   ├── auth.py             # Login, signup, logout
│   │   ├── dashboard.py        # Main dashboard
│   │   ├── store.py            # Store/inventory management
│   │   ├── repair.py           # Repair center
│   │   ├── service.py          # Service center
│   │   ├── ev.py               # EV charging
│   │   ├── payroll.py          # Staff & payroll
│   │   └── revenue.py          # Revenue collection (super admin)
│   └── utils/
│       └── seed.py             # Database seeding
└── frontend/
    ├── static/
    │   ├── css/main.css        # All styles (mobile-first)
    │   └── js/main.js          # Frontend JS
    └── templates/
        ├── base.html           # Base layout with nav
        ├── auth/               # Login & signup pages
        ├── dashboard/          # Main dashboard
        ├── store/              # Store management pages
        ├── repair/             # Repair center pages
        ├── service/            # Service center pages
        ├── ev/                 # EV charging pages
        ├── payroll/            # Staff & payroll pages
        └── revenue/            # Revenue collection pages
```

---

## 💡 Notes

- All amounts in Sri Lankan Rupees (Rs.)
- Mobile-first responsive design (optimized for 360px–600px)
- Dark automotive theme with orange accent colors
- To switch to MongoDB Atlas: update `MONGO_URI` in `.env`
