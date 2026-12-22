import streamlit as st
import mysql.connector
from pathlib import Path


def get_connection():
    """Open an HR Nexus MySQL-compatible database connection."""
    try:
        config = st.secrets["database"]
    except (KeyError, FileNotFoundError) as exc:
        raise RuntimeError(
            "Database configuration was not found. Create "
            ".streamlit/secrets.toml and add a [database] section."
        ) from exc

    required = ("host", "port", "user", "password", "database")
    missing = [key for key in required if not config.get(key)]
    if missing:
        raise RuntimeError(
            "Database configuration is missing: " + ", ".join(missing)
        )

    options = {
        "host": config["host"],
        "port": int(config["port"]),
        "user": config["user"],
        "password": config["password"],
        "database": config["database"],
        "connection_timeout": int(config.get("connection_timeout", 20)),
    }

    # Local MySQL can use no TLS. TiDB Cloud should use its CA certificate
    # with both certificate and hostname verification enabled.
    ssl_ca = config.get("ssl_ca", "")
    if ssl_ca:
        project_root = Path(__file__).resolve().parent.parent
        ca_path = (project_root / ssl_ca).resolve()
        if not ca_path.is_file():
            raise FileNotFoundError(f"CA certificate not found: {ca_path}")
        options.update({
            "ssl_ca": str(ca_path),
            "ssl_verify_cert": bool(config.get("ssl_verify_cert", True)),
            "ssl_verify_identity": bool(config.get("ssl_verify_identity", True)),
        })

    return mysql.connector.connect(**options)
