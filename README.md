# IRC 6WD Rover Drive-Train & Energy Sizing Simulator

Engineering sizing models, dynamic motor & battery calculations, and competition-ready report generation for the **International Rover Challenge (IRC)** six-wheel-drive rover.

---

## 🚀 Key Features

- **Dynamic Actuator Sizing:** Configure any bare base motor (Voltage, Torque, RPM, Rated & Stall Current) and gearbox reduction ratio ($1:G$) with real-time continuous and peak torque verification.
- **First-Principles Terramechanics:** Longitudinal dynamics on 45° inclines with red soil rolling resistance, normal force resolution, and 2.0 Safety Factor.
- **Battery Pack Optimization:** Conservative and Typical mission duty cycles, continuous/burst C-ratings, Depth-of-Discharge (DoD) margins, and matching cell series recommendations.
- **On-Demand Engineering Report Generator:** Generates professional 6-page `.docx` and `.pdf` reports (`IRC_Rover_DriveTrain_Sizing_Report.docx` / `.pdf`) dynamically reflecting your custom actuator parameters.

---

## 🛠️ Quick Start

### 1. Launch Interactive Simulator
```bash
python server.py
```
Open **`http://localhost:5173/`** in your web browser.

### 2. Generate Reports Manually (CLI)
```bash
python generate_report.py
```

---

## 📁 Repository Structure

```
├── IRC_Rover_DriveTrain_Sizing_Report.pdf   # Competition-ready 6-page PDF Report
├── IRC_Rover_DriveTrain_Sizing_Report.docx  # Competition-ready 6-page Word Report
├── generate_report.py                       # Dynamic Report Generator Script
├── server.py                                # Backend Server & Report Generation API
├── index.html                               # Interactive Simulator Web Interface
├── styles.css                               # Aerospace Design System (Vanilla CSS)
├── app.js                                   # Reactive Terramechanics & Motor Physics Engine
└── README.md
```

---

## 📜 License
MIT License. Built for IRC Student Robotics Rover Program.
