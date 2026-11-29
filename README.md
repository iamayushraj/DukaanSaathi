# DukaanSaathi 🏪

**Your Shop, Your Voice, Your Smart Business Assistant**

DukaanSaathi is a voice-first AI shop assistant designed for Indian shopkeepers (_dukaandars_). Manage your inventory, record sales, and get business insights — all through natural voice commands across **13 Indian languages** (Hindi, English India, Hinglish, Bengali, Tamil, Telugu, Marathi, Gujarati, Punjabi, Kannada, Malayalam, Odia, and Bhojpuri) using **self-hosted Whisper AI** or browser speech recognition. No paid external AI keys required.

---

## ✨ Features

- 🎙️ **Voice Commands & Self-Hosted Whisper STT** — Speak naturally with automatic silence detection (`faster-whisper` CPU INT8 or 1-tap instant Browser Speech) to record sales, add stock, create products, check stock, and get daily summaries
- 🌐 **13 Indian Languages** — Full multilingual UI, automatic language detection, product aliases, and spoken replies across Hindi, English, Hinglish, বাংলা, தமிழ், తెలుగు, मराठी, ગુજરાતી, ਪੰਜਾਬੀ, ಕನ್ನಡ, മലയാളം, ଓଡ଼ିଆ, and भोजपुरी
- 📊 **Smart Dashboard** — Real-time overview of today's sales, transactions, estimated gross profit, and low-stock alerts
- 📦 **Voice + Manual Inventory Management** — Add stock, create new products with duplicate guards, track stock movement history, and export CSV
- 💰 **Sales Tracking & Auto-Pricing** — Auto-calculates amounts for known products (`20kg sugar`, `20l oil`), supports inline editing before confirming, and maintains customer totals
- 📈 **Reports & Analytics** — 7-day sales trends, top-selling products, and payment method breakdowns

---

## 📸 Screenshots

### Dashboard Overview
![DukaanSaathi Dashboard](docs/screenshots/dashboard.png)

### Voice Assistant (Self-Hosted Whisper AI + Instant Browser Speech)
![Voice Assistant](docs/screenshots/voice-assistant.jpg)

### Voice Inventory Stock Addition Confirmation
![Voice Stock Addition Confirmation](docs/screenshots/voice-stock-confirmation.png)

### Sales & Inventory Management
| Sales History | Inventory & Stock Movements |
|:---:|:---:|
| ![Sales](docs/screenshots/sales.png) | ![Inventory](docs/screenshots/inventory.png) |

### Reports, Customers & 13-Language Settings
| Reports & Profit Analytics | Customer Records |
|:---:|:---:|
| ![Reports](docs/screenshots/reports.png) | ![Customers](docs/screenshots/customers.png) |

![13-Language Settings & Independent Voice Reply](docs/screenshots/settings-languages.png)

---

## 🛠️ Tech Stack

| Layer       | Technology                                         |
|-------------|----------------------------------------------------|
| Frontend    | React 18 + TypeScript + Vite + i18next             |
| UI          | Tailwind CSS                                       |
| Backend     | Python 3.11 + FastAPI                              |
| Database    | SQLite (via SQLAlchemy)                            |
| Voice STT   | Self-hosted `faster-whisper` (CPU INT8) + Web Speech |
| Proxy       | Nginx (Docker) / Vercel (`vercel.json`)            |
| Container   | Docker + Docker Compose / Render (`render.yaml`)   |

---

## 🚀 Quick Start

```bash
git clone https://github.com/iamayushraj/DukaanSaathi.git
cd DukaanSaathi
docker compose up --build
```

Then open **[http://localhost:3000](http://localhost:3000)** in your browser.

That's it! The app comes pre-seeded with sample products so you can start immediately.

---

## 📖 How to Use

1. **Open the Dashboard** — See your business overview: today's sales, profit, and low-stock alerts at a glance.
2. **Go to Voice Assistant** — Navigate to the Voice Assistant page from the sidebar.
3. **Click the mic or type a command** — Use the large microphone button to speak, or type your command in the text box.
4. **Try a sample command** — Click any of the sample command chips to see how it works.
5. **Confirm the sale** — Review the parsed items, quantities, and total, then hit "Confirm" to record it.
6. **Check updated data** — Head to Inventory or Sales pages to see your updated stock and transaction history.

---

## 🗣️ Sample Voice Commands

### Sales
| Command | Description |
|---------|-------------|
| `Ramesh ko 2 kilo cheeni aur 1 packet chai dena` | Record a sale for customer Ramesh |
| `Sharma ji ne 5 kg aata liya cash mein` | Record a cash sale for Sharma ji |
| `1 kg sugar and 2 kg rice for Priya` | English sale command |

### Stock Check
| Command | Description |
|---------|-------------|
| `Cheeni ka stock kitna hai?` | Check sugar stock |
| `How much rice is left?` | English stock query |

### Daily Summary
| Command | Description |
|---------|-------------|
| `Aaj ki sale kitni hui?` | Get today's sales summary |
| `Daily summary dikhao` | Show daily report |

---

## 🏗️ Architecture

```
┌──────────────┐     ┌───────────────┐     ┌──────────────┐     ┌──────────┐
│   Browser    │────▶│  Nginx (:80)  │────▶│ FastAPI      │────▶│  SQLite  │
│  React App   │     │  /api/ proxy  │     │  (:8000)     │     │   (.db)  │
└──────────────┘     └───────────────┘     └──────────────┘     └──────────┘
     Port 3000            Frontend              Backend            Volume
                         Container             Container          db_data
```

- The **React frontend** is served by Nginx on port 3000
- Nginx proxies all `/api/*` requests to the **FastAPI backend** on port 8000
- The backend stores data in **SQLite**, persisted via a Docker volume
- No CORS issues in production thanks to the Nginx reverse proxy

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/dashboard` | Dashboard data (today's stats, recent transactions, low stock) |
| `GET` | `/api/products` | List products (optional `?search=` filter) |
| `POST` | `/api/products` | Add a new product |
| `PUT` | `/api/products/{id}` | Update a product |
| `GET` | `/api/sales` | List sales (optional `?filter=today\|all`) |
| `GET` | `/api/sales/{id}` | Get sale details |
| `POST` | `/api/voice/parse` | Parse a voice command into structured data |
| `POST` | `/api/sales/confirm` | Confirm and record a sale |
| `GET` | `/api/reports/daily` | Daily sales report with profit |
| `GET` | `/api/customers` | List all customers |

---

## 💻 Development Setup (without Docker)

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend dev server runs on `http://localhost:5173` by default. Set `VITE_API_URL=http://localhost:8000` in `frontend/.env` for local development without Docker.

---

## 📁 Project Structure

```
dukaansaathi/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt
│   └── app/
│       ├── main.py              # FastAPI app entry point
│       ├── database.py          # SQLAlchemy engine & session
│       ├── models.py            # ORM models
│       ├── schemas.py           # Pydantic schemas
│       ├── seed.py              # Database seeding
│       ├── routers/
│       │   ├── products.py      # Product CRUD
│       │   ├── sales.py         # Sales endpoints
│       │   ├── voice.py         # Voice command parsing
│       │   ├── dashboard.py     # Dashboard data
│       │   ├── reports.py       # Reports
│       │   └── customers.py     # Customer management
│       └── services/
│           ├── voice_parser.py  # Hindi/Hinglish/English parser
│           └── product_matcher.py # Product alias matching
└── frontend/
    ├── Dockerfile
    ├── .dockerignore
    ├── nginx.conf
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── api/
        ├── components/
        ├── pages/
        └── types/
```

---

## ℹ️ Notes

- **Demo Mode** — The app ships with pre-seeded sample products (sugar, rice, flour, tea, oil, etc.) so you can try it immediately. All voice parsing is done locally on the backend using rule-based NLP — no external AI APIs or internet connection required.
- **Browser Compatibility** — Voice input uses the [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API). For best results, use **Google Chrome** or **Microsoft Edge**. If your browser doesn't support speech recognition, you can still type commands manually.
- **No Paid APIs** — DukaanSaathi requires zero API keys, zero subscriptions, and zero cloud services. Everything runs locally.

---

## 📄 License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for details.
