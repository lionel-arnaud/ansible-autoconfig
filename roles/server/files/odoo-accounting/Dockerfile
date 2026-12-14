ARG ODOO_BASE_IMAGE
FROM ${ODOO_BASE_IMAGE}

USER root
COPY requirements.txt /opt/odoo-accounting-requirements.txt
# Odoo and its system dependencies come from the official Debian package.
RUN /usr/bin/python3 -m pip install --break-system-packages --no-cache-dir \
    --only-binary=:all: --no-deps -r /opt/odoo-accounting-requirements.txt
USER odoo
