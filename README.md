# Factory Assets Tracking Communication System

## Problem Statement
Factories often struggle with tracking machines, tools, and equipment across different sectors and warehouses. Manual tracking methods like spreadsheets or paper logs lead to asset loss, unrecorded damage, delayed maintenance, and poor communication between the floor workers and the management team. When a machine breaks down, the delay in reporting it to the maintenance team directly impacts production efficiency.

## System Solution & Overview
This project provides a digital platform where factory assets are registered, tracked, and monitored efficiently. It bridges the communication gap by allowing workers to instantly report issues with physical assets directly to the management/admin team.

The system offers a structured way to handle the lifecycle of an asset from tracking its location to managing its maintenance logs and handling unforeseen issues.

## System Architecture

The project is built using a simple yet effective monolithic architecture:
- **Frontend (Client Layer)**: HTML5, CSS3, and JavaScript used for rendering user interfaces (Dashboard, Forms, Data Tables). Flask-Jinja2 templating is used to bind dynamic data to the UI.
- **Backend (Application Layer)**: Python using the Flask micro-framework. It handles routing, user sessions (Auth), business logic, and image uploads.
- **Database (Persistence Layer)**: SQLite. A lightweight, file-based relational database used for storing users, assets, maintenance logs, issue reports, and comments.

## Advantages
1. **Real-Time Monitoring**: Instantly view the status of all assets (Active, Maintenance, Damaged).
2. **Improved Communication**: Workers can instantly report issues, replacing slow manual reporting chains.
3. **Traceability**: Comprehensive maintenance history and issue tracking for every individual machine or tool.
4. **Security**: Role-Based Access Control (RBAC) ensures that only Admins can add/edit assets, while Workers can view assets and report issues.
5. **Visual Verification**: Support for image uploads ensures visual confirmation of the asset's condition.

## Future Enhancements
- **QR Code / Barcode Integration**: Generating a QR code for each asset so workers can scan it with their mobile phones to instantly open the asset details page.
- **Email/SMS Notifications**: Automatically notify admins when a critical issue is reported.
- **Predictive Maintenance**: Integrate basic machine learning to predict when an asset might need maintenance based on historical data.
- **REST API**: Decouple the backend to serve a mobile application or external dashboard.

---

## Execution Instructions

Follow these steps to run the project locally on your machine.

### Prerequisites
- Ensure you have **Python** installed on your system. You can download it from [python.org](https://www.python.org/downloads/).

### Step 1: Install Dependencies
Open your terminal or command prompt and install the required Python package (Flask and Werkzeug):
```bash
pip install flask werkzeug
```

### Step 2: Navigate to Project Directory
Navigate into the project directory if you aren't already there:
```bash
cd factory_assets_tracking_system
```

### Step 3: Run the Application
Start the Flask development server by running:
```bash
python app.py
```

*Note: On the first run, the SQLite database (`database.db`) will be automatically created and populated with sample data.*

### Step 4: Access the Website
Open your favorite web browser and navigate to:
```
http://127.0.0.1:5000
```

### Step 5: Test Credentials (Sample Data)
You can login using the automatically generated sample accounts:

**Admin Account:**
- **Username:** admin
- **Password:** admin123

**Worker Account:**
- **Username:** worker1
- **Password:** worker123
