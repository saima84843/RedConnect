# 🩸 RedConnect

**RedConnect** is a web-based blood donation platform built with Flask. It connects blood donors, patients and administrators in one place, making it easy to search for blood, request it, record donations and manage blood stock.

> Closing the gap in blood availability, one connection at a time.

---

## ✨ Features

### For users
- 🔍 **Search blood**: find available blood stock by blood group and location
- 📝 **Request blood**: submit a request with blood group, units, location and a message
- 📋 **Track requests**: see whether each request is Pending, Approved or Rejected
- ❤️ **Record donations**: log your donations, with a built-in 90-day eligibility rule
- 👤 **Profile**: update your details, switch donor status on or off, and read notifications

### For admins
- 📊 **Dashboard**: total requests, pending requests, total donors and today's active donors
- ✅ **Approve or reject requests**: the user is notified automatically with the admin's contact
- 🏥 **Stock management**: add, update and filter blood stock by group and location
- 👥 **User management**: search users, see donation eligibility, promote/demote admins and delete users

### Security
- 🔒 Passwords hashed with Werkzeug (scrypt)
- 🛡️ CSRF protection on every form (Flask-WTF)
- 🔑 Secret key loaded from an environment variable or a local file (never stored in code)
- ✔️ Input validation for units, dates, emails and required fields
- 🧱 Parameterized SQL queries to prevent SQL injection

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript, Jinja2 templates |
| Security | Werkzeug password hashing, Flask-WTF (CSRF) |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or newer
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/saima84843/RedConnect.git
   cd RedConnect
   ```

2. **Create and activate a virtual environment**
   ```bash
   # Windows
   py -m venv venv
   venv\Scripts\activate

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create an admin account**
   ```bash
   python create_admin.py
   ```
   Enter an email, a name and a password (at least 8 characters).

5. **Run the app**
   ```bash
   python app.py
   ```

6. Open **http://127.0.0.1:5000** in your browser.

The database (`redconnect.db`) and the secret key file (`secret_key.txt`) are created automatically on the first run.

---

## 📁 Project Structure

```
RedConnect/
├── app.py              # Flask routes and app setup
├── database.py         # Database connection and table creation
├── db_helpers.py       # Database query functions
├── create_admin.py     # Script to create or update an admin account
├── requirements.txt    # Python dependencies
├── static/
│   ├── css/            # Stylesheets
│   ├── img/            # Logo and images
│   └── js/             # Frontend scripts
└── templates/
    ├── components/     # Navbar and footer
    ├── base.html       # Base layout
    └── ...             # Page templates
```

---

## 🗄️ Database Tables

| Table | Purpose |
|---|---|
| `users` | User accounts, blood group, location, donor and admin status |
| `blood_stock` | Available blood units by group and location |
| `blood_requests` | Blood requests and their status |
| `donations` | Donation history for each user |
| `notifications` | Messages sent to users (for example, request approvals) |

---

## 🌐 Deployment Notes

Before deploying to a live server:
- Set a `SECRET_KEY` environment variable
- Turn off debug mode (`app.run(debug=False)`)
- Use a production server such as Gunicorn or Waitress instead of the Flask development server

---

## 👩‍💻 Author

**Saima Ajim**
GitHub: [@saima84843](https://github.com/saima84843)

---

⭐ If you found this project useful, consider giving it a star!
