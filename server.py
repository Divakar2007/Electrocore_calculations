"""
IRC Rover Drivetrain Simulator - Interactive Dynamic Backend Server
Serves the web UI and provides an on-demand report generation API for custom motor specs.
"""

import os
import sys
import json
import http.server
import socketserver
from urllib.parse import urlparse

# Set UTF-8 encoding for standard output on Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from generate_report import generate_report

PORT = 5173
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class DynamicReportHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/generate-report':
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(content_length).decode('utf-8')
                data = json.loads(body) if body else {}

                motor_name = data.get('motorName', 'Custom Motor')
                gear_ratio = data.get('gearRatio', 181)
                print(f"[API] Generating custom report for motor: {motor_name} (1:{gear_ratio})...")

                docx_path = os.path.join(DIRECTORY, "IRC_Rover_DriveTrain_Sizing_Report.docx")
                pdf_path = os.path.join(DIRECTORY, "IRC_Rover_DriveTrain_Sizing_Report.pdf")

                # Generate dynamic report
                generate_report(config=data, output_docx=docx_path, output_pdf=pdf_path)

                response = {
                    "success": True,
                    "message": "Custom motor sizing report generated successfully!",
                    "docx": "IRC_Rover_DriveTrain_Sizing_Report.docx",
                    "pdf": "IRC_Rover_DriveTrain_Sizing_Report.pdf"
                }

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode('utf-8'))
                return

            except Exception as e:
                print(f"[API ERROR] Failed to generate report: {e}")
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                err_resp = {"success": False, "error": str(e)}
                self.wfile.write(json.dumps(err_resp).encode('utf-8'))
                return

        self.send_response(404)
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

if __name__ == '__main__':
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), DynamicReportHandler) as httpd:
        print(f"[SERVER] IRC Rover Interactive Server running at http://localhost:{PORT}")
        httpd.serve_forever()
