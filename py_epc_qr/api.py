"""API server (fastapi) for py-epc-qr."""

import logging

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import JSONResponse

from py_epc_qr.transaction import consumer_epc_qr

# Configure logging to show timestamps and error levels
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

app = FastAPI(title="EPC QR Generator API")


# Generation endpoint
# /generate?beneficiary=Mister T&iban=DE33100205000001194700
# &amount=10&remittance=Danke&format=png
@app.get("/generate")
async def generate_qr(
    beneficiary: str = Query(..., description="The name of the recipient"),
    iban: str = Query(..., description="The recipient's IBAN"),
    amount: float = Query(..., description="The transfer amount"),
    remittance: str = Query(..., description="Reason for payment"),
    format: str = "png",
):
    try:
        # Business logic: generating the QR object
        qr = consumer_epc_qr(beneficiary, iban, amount, remittance)

        media_types = {
            "png": "image/png",
            "svg": "image/svg+xml",
            "eps": "application/postscript",
        }

        if format == "png_base64":
            return {"base64": qr.to_qr_base64_png()}

        if format in media_types:
            content = qr.to_qr_io(extension=format).getvalue()
            return Response(content=content, media_type=media_types[format])

        # If format is invalid, we don't need to log this as a "system error"
        # because it's a user input error (400)
        return JSONResponse(
            status_code=400,
            content={
                "error": (
                    f"Invalid format '{format}'. "
                    "Supported: png, png_base64, svg, eps."
                )
            },
        )

    except Exception as e:
        # LOG the detailed error for the developer
        logger.error(f"Failed to generate QR code: {e}", exc_info=True)

        # RETURN a clean, safe message to the user
        raise HTTPException(
            status_code=400,
            detail=(
                "Could not generate QR code. "
                "Please check that your IBAN and amount are valid."
            ),
        )


@app.get("/")
async def read_root():
    return {"message": "Welcome to py-epc-qr API"}


def serve_api(host: str = "0.0.0.0", port: int = 8000, **kwargs):
    import uvicorn

    uvicorn.run(app, host=host, port=port, **kwargs)
