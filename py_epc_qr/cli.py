"""Implements the command line interface (CLI)."""

import argparse
import pathlib
import sys
import typing

from py_epc_qr import __version__
from py_epc_qr.api import serve_api
from py_epc_qr.checks import (
    check_amount,
    check_beneficiary,
    check_iban,
    check_remittance_unstructured,
    validate_prompt,
)
from py_epc_qr.transaction import consumer_epc_qr
from py_epc_qr.wsgi_api import serve_wsgi_api


def robust_prompt(text, val_func, error_msg, converter=str) -> typing.Any:
    """
    Helper to mimic typer.prompt with validation and re-entry.
    """
    while True:
        try:
            user_input = input(f"{text}: ").strip()
            converted_val = converter(user_input)

            if validate_prompt(val_func(converted_val)):
                return converted_val

            print(f"Error: {error_msg}")

        except (ValueError, TypeError):
            print("Error: Invalid input format.")


def create_command(args):
    """Logic for the 'create' subcommand."""
    if args.from_yaml:
        print("Creating qr code from yaml...")
        epc = consumer_epc_qr.from_yaml(args.from_yaml)

    else:
        beneficiary = robust_prompt(
            "Enter the beneficiary",
            check_beneficiary,
            "The beneficiary is not valid.",
        )

        iban = robust_prompt(
            "Enter the IBAN", check_iban, "The IBAN appears incorrect."
        )

        amount: float = robust_prompt(
            "Enter the amount",
            check_amount,
            "The amount appears incorrect (must be a number).",
            converter=float,
        )

        remittance = robust_prompt(
            "Enter reason for payment",
            check_remittance_unstructured,
            "The value for the remittance appears incorrect.",
        )

        epc = consumer_epc_qr(beneficiary, iban, amount, remittance)

    epc.to_qr(args.output)
    print(epc.to_qr_terminal_text())
    output_path = pathlib.Path(args.output).absolute()
    print(f"🎉🎉🎉 You may view your QR code at '{output_path}' 🎉🎉🎉")


def main():
    parser = argparse.ArgumentParser(
        description="Create EPC-compliant QR codes for wire transfers.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    subparsers = parser.add_subparsers(
        dest="command", help="Available commands"
    )

    # --- Create Subcommand ---
    create_parser = subparsers.add_parser(
        "create",
        help="Create EPC-compliant QR code for IBAN-based wire transfer.",
    )
    create_parser.add_argument(
        "--output",
        default="qr.png",
        help="Name of generated QR code PNG file.",
    )
    create_parser.add_argument(
        "--from-yaml",
        default="",
        help="Specify YAML file from which to create QR code.",
    )

    # --- Version Subcommand ---
    subparsers.add_parser("version", help="Show version and exit.")

    # --- API Subcommand ---
    api_parser = subparsers.add_parser("api", help="Start the API server.")
    api_parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind the API server to.",
    )
    api_parser.add_argument(
        "--port",
        default=8000,
        type=int,
        help="Port to bind the API server to.",
    )

    # --- WSGI API Subcommand ---
    api_parser = subparsers.add_parser(
        "wsgi-api", help="Start the WSGI API server."
    )
    api_parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind the WSGI API server to.",
    )
    api_parser.add_argument(
        "--port",
        default=8000,
        type=int,
        help="Port to bind the WSGI API server to.",
    )

    # Check if no arguments were passed
    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(1)

    args = parser.parse_args()

    # Routing logic
    if args.command == "create":
        create_command(args)

    elif args.command == "version":
        print(f"py-epc-qr v{__version__}")

    elif args.command == "api":
        print("Starting API server...")
        serve_api(host=args.host, port=args.port)

    elif args.command == "wsgi-api":
        print("Starting WSGI API server...")
        serve_wsgi_api(host=args.host, port=args.port)

    else:
        # This catches cases where a subcommand is missing
        # even if flags were passed
        parser.print_help()
