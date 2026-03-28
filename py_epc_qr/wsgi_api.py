import logging

from flask import Flask, jsonify, request, send_file

from py_epc_qr.transaction import consumer_epc_qr

app = Flask(__name__)

# Configure Logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


@app.route("/generate", methods=["GET"])
def generate_qr():
    # Get parameters from query string
    beneficiary = request.args.get("beneficiary")
    iban = request.args.get("iban")
    amount_raw = request.args.get("amount")
    remittance = request.args.get("remittance")
    fmt = request.args.get("format", "png")

    # Basic validation of presence
    if not all([beneficiary, iban, amount_raw, remittance]):
        return jsonify({"error": "Missing required parameters"}), 400

    try:
        amount = float(amount_raw)
        qr = consumer_epc_qr(beneficiary, iban, amount, remittance)

        if fmt == "png_base64":
            return jsonify({"base64": qr.to_qr_base64_png()})

        # Define MIME types
        media_types = {
            "png": "image/png",
            "svg": "image/svg+xml",
            "eps": "application/postscript",
        }

        if fmt in media_types:
            # Get the buffer from your library
            buffer = qr.to_qr_io(extension=fmt)
            buffer.seek(0)  # Ensure we are at the start of the stream

            # send_file handles the Content-Type
            # and download headers beautifully
            return send_file(
                buffer,
                mimetype=media_types[fmt],
                as_attachment=True,
                download_name=f"epc-qr.{fmt}",
            )

        return jsonify({"error": f"Invalid format '{fmt}'"}), 400

    except Exception as error:
        # Log the full error internally
        logger.error("API Generation Error: %s", error, exc_info=True)
        # Return a generic message to the user
        return jsonify(
            {"error": "Could not generate QR code. Verify IBAN and amount."}
        ), 400


def serve_wsgi_api(host: str = "0.0.0.0", port: int = 8000, **kwargs):
    """Run the WSGI application using Gunicorn."""
    from gunicorn.app.wsgiapp import WSGIApplication

    class FlaskApp(WSGIApplication):
        def __init__(self, app, options=None):
            self.options = options or {}
            self.application = app
            super().__init__()

        def load_config(self):
            for key, value in self.options.items():
                self.cfg.set(key, value)

        def load(self):
            return self.application

    FlaskApp(app, options={"bind": f"{host}:{port}"}).run()
